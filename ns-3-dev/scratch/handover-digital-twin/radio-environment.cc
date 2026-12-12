/* SPDX-License-Identifier: GPL-2.0-only */
#include "radio-environment.h"

#include "experiment-config.h"

#include "ns3/buildings-module.h"
#include "ns3/nr-gnb-net-device.h"
#include "ns3/nr-ue-net-device.h"
#include "ns3/propagation-module.h"
#include "ns3/simulator.h"
#include "ns3/spectrum-channel.h"

#include <algorithm>
#include <array>
#include <cmath>
#include <fstream>
#include <memory>
#include <sstream>
#include <vector>

using namespace ns3;

namespace hdt
{

namespace
{

/** A cell or UE endpoint for geometry sampling. */
struct Endpoint
{
    uint64_t id;                 ///< Cell ID or IMSI
    Ptr<MobilityModel> mobility; ///< Mobility and building metadata
};

/** State for periodic LOS observations, owned by its scheduled event. */
struct LosObserver
{
    std::ofstream csv;                       ///< Geometry samples
    Ptr<ChannelConditionModel> condition;    ///< Model used by propagation and fading
    std::vector<Endpoint> gnbs;               ///< gNB endpoints
    std::vector<Endpoint> ues;                ///< UE endpoints
    Time interval;                           ///< Sampling interval
    Time end;                                ///< Exclusive end time
};

/** Record the deterministic geometry without sampling any stochastic channel realization. */
void
SampleLos(std::shared_ptr<LosObserver> observer)
{
    const auto now = Simulator::Now();
    for (const auto& ue : observer->ues)
    {
        for (const auto& gnb : observer->gnbs)
        {
            const auto condition = observer->condition->GetChannelCondition(gnb.mobility,
                                                                             ue.mobility);
            observer->csv << now.GetNanoSeconds() << ',' << ue.id << ',' << gnb.id << ','
                          << (condition->IsLos() ? "LOS" : "NLOS") << ','
                          << static_cast<int>(condition->GetO2iCondition()) << '\n';
        }
    }
    observer->csv.flush();
    NS_ABORT_MSG_IF(!observer->csv, "Could not write LOS observations");
    if (now + observer->interval < observer->end)
    {
        Simulator::Schedule(observer->interval, &SampleLos, observer);
    }
}

/** Read the mobility object attached to a radio node. */
Ptr<MobilityModel>
Mobility(Ptr<NetDevice> device)
{
    return device->GetNode()->GetObject<MobilityModel>();
}

} // namespace

void
InstallBuildings(const ExperimentConfig& config,
                 const NodeContainer& gnbs,
                 const NodeContainer& ues,
                 const std::filesystem::path& output)
{
    if (config.buildingsFile.empty())
    {
        return;
    }
    std::ifstream source(config.buildingsFile);
    NS_ABORT_MSG_IF(!source, "Could not open building boxes");
    std::ofstream snapshot(output / "buildings.csv");
    const std::string header = "xmin,xmax,ymin,ymax,zmin,zmax";
    std::string line;
    NS_ABORT_MSG_IF(!std::getline(source, line), "Missing building CSV header");
    if (!line.empty() && line.back() == '\r')
    {
        line.pop_back();
    }
    NS_ABORT_MSG_IF(line != header, "Invalid building CSV header");
    snapshot << header << '\n';
    std::size_t count = 0;
    while (std::getline(source, line))
    {
        const auto original = line;
        if (line.find_first_not_of(" \t\r") == std::string::npos)
        {
            continue;
        }
        NS_ABORT_MSG_IF(std::count(line.begin(), line.end(), ',') != 5, "Invalid building box");
        std::replace(line.begin(), line.end(), ',', ' ');
        std::istringstream fields(line);
        std::array<double, 6> box{};
        for (auto& value : box)
        {
            NS_ABORT_MSG_IF(!(fields >> value) || !std::isfinite(value), "Invalid building bound");
        }
        std::string trailing;
        NS_ABORT_MSG_IF(fields >> trailing, "Unexpected building box field");
        NS_ABORT_MSG_IF(box[0] >= box[1] || box[2] >= box[3] || box[4] >= box[5],
                        "Building box must have positive dimensions");
        auto building = CreateObject<Building>();
        building->SetBoundaries(Box(box[0], box[1], box[2], box[3], box[4], box[5]));
        snapshot << original << '\n';
        ++count;
    }
    snapshot.close();
    NS_ABORT_MSG_IF(!source.eof() || !snapshot || count == 0, "Could not load building boxes");
    BuildingsHelper::Install(gnbs);
    BuildingsHelper::Install(ues);
}

void
ConfigureEnvironment(const ExperimentConfig& config,
                     Ptr<SpectrumChannel> channel,
                     const NetDeviceContainer& gnbs,
                     const NetDeviceContainer& ues,
                     const std::filesystem::path& output)
{
    auto loss = channel->GetPropagationLossModel();
    if (config.condition == "Buildings")
    {
        auto record = std::make_shared<LosObserver>();
        record->csv.open(output / "los-state.csv");
        record->csv << "time_ns,imsi,cell,condition,o2i_code\n";
        record->condition = DynamicCast<ThreeGppPropagationLossModel>(loss)->GetChannelConditionModel();
        for (auto it = gnbs.Begin(); it != gnbs.End(); ++it)
        {
            record->gnbs.push_back({DynamicCast<NrGnbNetDevice>(*it)->GetCellId(), Mobility(*it)});
        }
        for (auto it = ues.Begin(); it != ues.End(); ++it)
        {
            record->ues.push_back({DynamicCast<NrUeNetDevice>(*it)->GetImsi(), Mobility(*it)});
        }
        record->interval = MilliSeconds(config.gridMs);
        record->end = Seconds(config.duration);
        Simulator::ScheduleNow(&SampleLos, record);
    }

    if (config.attenuationDb > 0)
    {
        auto overlay = CreateObject<MatrixPropagationLossModel>();
        overlay->SetDefaultLoss(0);
        while (loss->GetNext())
        {
            loss = loss->GetNext();
        }
        loss->SetNext(overlay);
        auto gnb = gnbs.Get(config.attenuationGnb);
        auto ue = ues.Get(config.attenuationUe);
        auto a = Mobility(gnb);
        auto b = Mobility(ue);
        auto csv = std::make_shared<std::ofstream>(output / "attenuation-events.csv");
        *csv << "time_ns,imsi,cell,extra_loss_db\n";
        const auto change = [overlay, a, b, csv, imsi = DynamicCast<NrUeNetDevice>(ue)->GetImsi(),
                             cell = DynamicCast<NrGnbNetDevice>(gnb)->GetCellId()](double db) {
            overlay->SetLoss(a, b, db, true);
            *csv << Simulator::Now().GetNanoSeconds() << ',' << imsi << ',' << cell << ',' << db
                 << std::endl;
            NS_ABORT_MSG_IF(!*csv, "Could not write attenuation events");
        };
        Simulator::Schedule(Seconds(config.attenuationStart),
                            [change, db = config.attenuationDb]() { change(db); });
        Simulator::Schedule(Seconds(config.attenuationEnd), [change]() { change(0.0); });
    }
}

} // namespace hdt
