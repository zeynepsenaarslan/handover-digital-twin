/*
 * SPDX-License-Identifier: GPL-2.0-only
 */

#include "initial-selection.h"
#include "experiment-config.h"

#include "ns3/mobility-model.h"
#include "ns3/nr-module.h"

#include <algorithm>
#include <cmath>
#include <fstream>
#include <iomanip>
#include <limits>
#include <map>

using namespace ns3;

namespace hdt
{
namespace
{

/** Results of an initial cell scan, indexed by NR cell ID. */
using Scores = std::map<uint16_t, double>;

/** Run the local initial association engine, optionally using its legacy ranking. */
Scores
Scan(Ptr<NetDevice> ue, const NetDeviceContainer& gnbs, bool legacy = false)
{
    auto scan = CreateObject<NrInitialAssociation>();
    scan->AssignStreams(1000000 + ue->GetNode()->GetId());
    scan->SetUeDevice(ue);
    scan->SetGnbDevices(gnbs);
    if (!legacy)
    {
        return scan->GetCellRsrps();
    }
    scan->FindAssociatedGnb();
    Scores scores;
    for (uint32_t i = 0; i < gnbs.GetN(); ++i)
    {
        scores.emplace(DynamicCast<NrGnbNetDevice>(gnbs.Get(i))->GetCellId(), scan->GetMaxRsrp(i));
    }
    return scores;
}

/** Audit repeated scans and power sweeps of an already initialized, stationary link set. */
void
Audit(Ptr<NetDevice> ue, const NetDeviceContainer& gnbs, std::ostream& out)
{
    NetDeviceContainer reverse;
    for (uint32_t i = gnbs.GetN(); i > 0; --i)
    {
        reverse.Add(gnbs.Get(i - 1));
    }
    Scan(ue, gnbs);
    Scan(ue, gnbs);
    for (double firstPower : {30., 40., 0., -5.})
    {
        NrHelper::GetGnbPhy(gnbs.Get(0), 0)->SetTxPower(firstPower);
        for (bool legacy : {false, true})
        {
            for (bool reversed : {false, true})
            {
                const auto scores = Scan(ue, reversed ? reverse : gnbs, legacy);
                for (const auto& [cell, score] : scores)
                {
                    out << firstPower << ',' << legacy << ',' << reversed << ',' << cell << ',';
                    if (std::isfinite(score))
                    {
                        out << score;
                    }
                    out << '\n';
                }
            }
        }
    }
}

} // namespace

void
AttachInitial(const ExperimentConfig& config,
              Ptr<NrHelper> nr,
              const NetDeviceContainer& ues,
              const NetDeviceContainer& gnbs,
              const std::filesystem::path& output)
{
    if (config.association == "closest" && !config.associationAudit)
    {
        nr->AttachToClosestGnb(ues, gnbs);
        return;
    }
    Simulator::ScheduleNow([config, nr, &ues, gnbs, output]() {
        // A common positive transmit value makes the native extra factor common.
        // Restore the true per-cell PSD scale in dB before ranking.
        constexpr double referenceDbm = 30;
        std::vector<double> powers;
        for (auto gnb = gnbs.Begin(); gnb != gnbs.End(); ++gnb)
        {
            auto phy = NrHelper::GetGnbPhy(*gnb, 0);
            NS_ABORT_MSG_IF(phy->GetRbNum() < NR_NUM_BANDS_FOR_SSB,
                            "Initial association requires enough PRBs for the SSB scan");
            powers.push_back(phy->GetTxPower());
            phy->SetTxPower(referenceDbm);
        }
        auto numerology = NrHelper::GetGnbPhy(gnbs.Get(0), 0)->GetNumerology();
        std::ofstream candidates(output / "initial-candidates.csv");
        candidates << std::setprecision(15)
                   << "imsi,cell,distance_m,tx_dbm,reference_score_db,selection_score_db,closest,"
                      "strongest,selected\n";
        std::vector<Ptr<NetDevice>> selectedDevices;
        for (auto ue = ues.Begin(); ue != ues.End(); ++ue)
        {
            auto phy = NrHelper::GetUePhy(*ue, 0);
            phy->SetNumerology(numerology);
            const auto position = (*ue)->GetNode()->GetObject<MobilityModel>()->GetPosition();
            const auto scores = Scan(*ue, gnbs);
            uint32_t closest = 0, strongest = 0;
            double bestDistance = std::numeric_limits<double>::infinity();
            double bestScore = -std::numeric_limits<double>::infinity();
            std::vector<double> distances;
            std::vector<double> corrected;
            for (uint32_t i = 0; i < gnbs.GetN(); ++i)
            {
                auto gnb = DynamicCast<NrGnbNetDevice>(gnbs.Get(i));
                auto distance = CalculateDistance(
                    position, gnb->GetNode()->GetObject<MobilityModel>()->GetPosition());
                auto it = scores.find(gnb->GetCellId());
                double score = it == scores.end() ? -std::numeric_limits<double>::infinity()
                                                 : it->second + powers[i] - referenceDbm;
                if (distance < bestDistance)
                {
                    bestDistance = distance;
                    closest = i;
                }
                if (score > bestScore)
                {
                    bestScore = score;
                    strongest = i;
                }
                distances.push_back(distance);
                corrected.push_back(score);
            }
            NS_ABORT_MSG_IF(config.association == "score" && !std::isfinite(bestScore),
                            "No finite initial association score");
            const auto selected = config.association == "score" ? strongest : closest;
            selectedDevices.push_back(gnbs.Get(selected));
            auto imsi = DynamicCast<NrUeNetDevice>(*ue)->GetImsi();
            for (uint32_t i = 0; i < gnbs.GetN(); ++i)
            {
                candidates << imsi << ',' << DynamicCast<NrGnbNetDevice>(gnbs.Get(i))->GetCellId()
                           << ',' << distances[i] << ',' << powers[i] << ',';
                if (std::isfinite(corrected[i]))
                {
                    candidates << corrected[i] - powers[i] + referenceDbm;
                }
                candidates << ',';
                if (std::isfinite(corrected[i]))
                {
                    candidates << corrected[i];
                }
                candidates << ',' << (i == closest) << ',' << (i == strongest && std::isfinite(bestScore))
                           << ',' << (config.association != "native-audit" && i == selected) << '\n';
            }
        }
        candidates.close();
        NS_ABORT_MSG_IF(!candidates, "Could not write initial association scores");
        if (config.associationAudit)
        {
            std::ofstream audit(output / "initial-audit.csv");
            audit << std::setprecision(15) << "first_cell_tx_dbm,legacy,reversed,cell,score_db\n";
            Audit(ues.Get(0), gnbs, audit);
            audit.close();
            NS_ABORT_MSG_IF(!audit, "Could not write initial association audit");
        }
        for (uint32_t i = 0; i < gnbs.GetN(); ++i)
        {
            NrHelper::GetGnbPhy(gnbs.Get(i), 0)->SetTxPower(powers[i]);
        }
        if (config.association == "native-audit")
        {
            nr->AttachToMaxRsrpGnb(ues, gnbs);
            return;
        }
        for (uint32_t i = 0; i < ues.GetN(); ++i)
        {
            nr->AttachToGnb(ues.Get(i), selectedDevices[i]);
        }
    });
}
} // namespace hdt
