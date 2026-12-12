/*
 * SPDX-License-Identifier: GPL-2.0-only
 */

#include "experiment-config.h"
#include "external-handover.h"
#include "initial-selection.h"
#include "quality-metrics.h"
#include "radio-environment.h"
#include "telemetry.h"
#include "topology.h"
#include "traffic.h"

#include "ns3/antenna-module.h"
#include "ns3/core-module.h"
#include "ns3/internet-module.h"
#include "ns3/mobility-module.h"
#include "ns3/nr-module.h"
#include "ns3/spectrum-module.h"

#include <sys/resource.h>

#include <chrono>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <numbers>
#include <set>

using namespace ns3;

namespace
{

/**
 * Create the NR installer with the experiment's PHY, antennas and handover policy.
 * @param config Experiment parameters
 * @param epc EPC helper shared by the devices
 * @return Configured NR installer
 */
Ptr<NrHelper>
MakeNrHelper(const hdt::ExperimentConfig& config, Ptr<NrPointToPointEpcHelper> epc)
{
    auto nr = CreateObject<NrHelper>();
    nr->SetEpcHelper(epc);
    nr->SetSchedulerAttribute("EnableSrsInUlSlots", BooleanValue(config.srs));
    nr->SetSchedulerAttribute("EnableSrsInFSlots", BooleanValue(config.srs));
    auto beamforming = CreateObject<IdealBeamformingHelper>();
    beamforming->SetAttribute("BeamformingMethod", TypeIdValue(DirectPathBeamforming::GetTypeId()));
    nr->SetBeamformingHelper(beamforming);
    nr->SetGnbPhyAttribute("Numerology", UintegerValue(config.numerology));
    if (!config.tddPattern.empty())
    {
        nr->SetGnbPhyAttribute("Pattern", StringValue(config.tddPattern));
    }
    nr->SetGnbPhyAttribute("TxPower", DoubleValue(config.gnbPower));
    nr->SetUePhyAttribute("TxPower", DoubleValue(config.uePower));
    nr->SetUePhyAttribute("UeMeasurementsFilterPeriod", TimeValue(MilliSeconds(config.measurementMs)));
    nr->SetGnbAntennaAttribute("NumRows", UintegerValue(config.gnbRows));
    nr->SetGnbAntennaAttribute("NumColumns", UintegerValue(config.gnbColumns));
    nr->SetUeAntennaAttribute("NumRows", UintegerValue(config.ueRows));
    nr->SetUeAntennaAttribute("NumColumns", UintegerValue(config.ueColumns));
    Ptr<AntennaModel> element;
    if (config.directional || config.sectors == 3)
    {
        element = CreateObject<ThreeGppAntennaModel>();
    }
    else
    {
        element = CreateObject<IsotropicAntennaModel>();
    }
    nr->SetGnbAntennaAttribute("AntennaElement", PointerValue(element));
    nr->SetGnbAntennaAttribute("DowntiltAngle",
                              DoubleValue(config.downtilt * std::numbers::pi / 180));
    nr->SetUeAntennaAttribute("AntennaElement", PointerValue(CreateObject<IsotropicAntennaModel>()));

    if (config.handover)
    {
        nr->SetHandoverAlgorithmType("ns3::NrA3RsrpHandoverAlgorithm");
        nr->SetHandoverAlgorithmAttribute("Hysteresis", DoubleValue(config.hysteresis));
        nr->SetHandoverAlgorithmAttribute("TimeToTrigger", TimeValue(MilliSeconds(config.tttMs)));
    }
    else
    {
        nr->SetHandoverAlgorithmType("ns3::NrNoOpHandoverAlgorithm");
    }
    return nr;
}

/**
 * Write the physical cell mapping and apply per-sector azimuths.
 * @param config Experiment parameters
 * @param topology Physical positions and sector bearings
 * @param gnbs NR gNB devices
 * @param output Cell mapping stream
 */
void
ConfigureSectors(const hdt::ExperimentConfig& config,
                 const hdt::Topology& topology,
                 const NetDeviceContainer& gnbs,
                 std::ostream& output)
{
    output << "site,sector,cell,bearing_rad,x_m,y_m,z_m\n";
    output << std::setprecision(12);
    for (uint32_t i = 0; i < gnbs.GetN(); ++i)
    {
        auto device = DynamicCast<NrGnbNetDevice>(gnbs.Get(i));
        auto phy = NrHelper::GetGnbPhy(device, 0);
        auto antenna = phy->GetSpectrumPhy()->GetAntenna();
        antenna->SetAttribute("BearingAngle", DoubleValue(topology.bearings.at(i)));
        const auto position = device->GetNode()->GetObject<MobilityModel>()->GetPosition();
        output << i / config.sectors << ',' << i % config.sectors << ',' << device->GetCellId()
               << ',' << topology.bearings.at(i) << ',' << position.x << ',' << position.y << ','
               << position.z << '\n';
    }
}

/**
 * Read the process high-water RAM mark on Linux.
 * @return Peak resident memory in KiB
 */
long
PeakRamKiB()
{
    rusage usage{};
    NS_ABORT_MSG_IF(getrusage(RUSAGE_SELF, &usage) != 0, "getrusage failed");
    return usage.ru_maxrss;
}

} // namespace

/**
 * Execute one experiment and write its provenance, traces and metrics.
 * @param argc Argument count
 * @param argv Command line arguments
 * @return Process exit code
 */
int
main(int argc, char** argv)
{
    const auto start = std::chrono::steady_clock::now();
    hdt::ExperimentConfig config;
    config.Parse(argc, argv);
    const std::filesystem::path output(config.output);
    std::filesystem::create_directories(output);
    NS_ABORT_MSG_IF(!std::filesystem::is_empty(output), "Output directory must be empty");
    std::ofstream settings(output / "arguments.txt");
    settings << config.Arguments();
    settings.close();
    NS_ABORT_MSG_IF(!settings, "Could not write experiment arguments");

    RngSeedManager::SetSeed(config.seed);
    RngSeedManager::SetRun(config.run);
    Config::SetDefault("ns3::ThreeGppChannelModel::UpdatePeriod",
                       TimeValue(MilliSeconds(config.channelMs)));
    auto topology = hdt::BuildTopology(config);
    hdt::InstallBuildings(config, topology.gnbs, topology.ues, output);
    auto epc = CreateObject<NrPointToPointEpcHelper>();
    auto nr = MakeNrHelper(config, epc);

    auto channelHelper = CreateObject<NrChannelHelper>();
    channelHelper->ConfigureFactories("UMi", config.condition, "ThreeGpp");
    channelHelper->SetPathlossAttribute("ShadowingEnabled", BooleanValue(config.shadowing));
    if (config.condition == "Default")
    {
        channelHelper->SetChannelConditionModelAttribute("UpdatePeriod",
                                                         TimeValue(MilliSeconds(config.conditionMs)));
    }
    CcBwpCreator creator;
    auto band = creator.CreateOperationBandContiguousCc(
        CcBwpCreator::SimpleOperationBandConf(config.frequency, config.bandwidth, 1));
    channelHelper->AssignChannelsToBands({band});
    auto bwps = CcBwpCreator::GetAllBwps({band});

    const auto gnbs = nr->InstallGnbDevice(topology.gnbs, bwps);
    std::ofstream patterns(output / "tdd-pattern.csv");
    patterns << "gnb_index,bwp,pattern\n";
    for (uint32_t index = 0; index < gnbs.GetN(); ++index)
    {
        const auto pattern = NrHelper::GetGnbPhy(gnbs.Get(index), 0)->GetPattern();
        NS_ABORT_MSG_IF(!config.tddPattern.empty() && pattern != config.tddPattern,
                        "Effective gNB TDD pattern differs from experiment configuration");
        patterns << index << ",0," << pattern << '\n';
    }
    patterns.close();
    NS_ABORT_MSG_IF(!patterns, "Could not write effective gNB TDD patterns");
    if (config.firstGnbPowerOffsetDb != 0)
    {
        NrHelper::GetGnbPhy(gnbs.Get(0), 0)->SetTxPower(config.gnbPower + config.firstGnbPowerOffsetDb);
    }
    const auto ues = nr->InstallUeDevice(topology.ues, bwps);
    const auto sharedChannel = bwps.at(0).get()->GetChannel();
    hdt::ConfigureEnvironment(config, sharedChannel, gnbs, ues, output);
    std::ofstream cells(output / "cells.csv");
    ConfigureSectors(config, topology, gnbs, cells);
    cells.close();
    NS_ABORT_MSG_IF(!cells, "Could not write cell mapping");

    auto [remoteHost, remoteAddress] = epc->SetupRemoteHost("100Gb/s", 2500, MilliSeconds(1));
    InternetStackHelper internet;
    internet.Install(topology.ues);
    const auto ueAddresses = epc->AssignUeIpv4Address(ues);
    nr->AssignStreams({.assignEpc = true, .gnbDevs = gnbs, .ueDevs = ues});
    nr->AddX2Interface(topology.gnbs);
    hdt::Telemetry telemetry(output, MilliSeconds(config.pingPongMs));
    telemetry.Attach(ues, gnbs);
    hdt::QualityMetrics quality(output);
    quality.AttachRadio(ues, gnbs);
    hdt::AttachInitial(config, nr, ues, gnbs, output);
    const auto flows = hdt::InstallTraffic(config, ues, ueAddresses, remoteHost, remoteAddress, output);
    quality.AttachTraffic(flows);
    const auto stop = Seconds(config.duration);
    hdt::LiveHandover live;
    if (!config.twinSocket.empty())
    {
        live = hdt::MakeLiveHandover(config.twinSocket, output, nr, ues, gnbs, stop,
                                     MilliSeconds(config.twinDelayMs), config.twinTimeoutMs);
        telemetry.SetGridCallback([&](uint64_t gridEnd) {
            live.observe(gridEnd, quality.FlushSlots());
        });
    }
    telemetry.StartGrid(MilliSeconds(config.gridMs), stop);

    std::function<void()> finishExternal;
    if (!config.handoverDecisions.empty())
    {
        finishExternal =
            hdt::ScheduleExternalHandovers(config.handoverDecisions, output, nr, ues, gnbs, stop);
    }

    Simulator::Stop(stop);
    Simulator::Run();
    if (finishExternal)
    {
        finishExternal();
    }
    if (live.finish)
    {
        live.finish();
    }
    telemetry.Finish();
    quality.Finish(stop, flows, config.packetSize);
    std::set<Ptr<NetDevice>> registered;
    for (std::size_t i = 0; i < sharedChannel->GetNDevices(); ++i)
    {
        registered.insert(sharedChannel->GetDevice(i));
    }
    for (const auto* devices : {&gnbs, &ues})
    {
        for (auto it = devices->Begin(); it != devices->End(); ++it)
        {
            NS_ABORT_MSG_IF(!registered.contains(*it), "Device missing from the shared BWP channel");
        }
    }
    std::ofstream traffic(output / "traffic.csv");
    const auto receiving = hdt::WriteTraffic(traffic, flows);
    traffic.close();
    NS_ABORT_MSG_IF(!traffic, "Could not write traffic counters");
    const auto [hoStart, hoSuccess, hoError] = telemetry.Handovers();
    Simulator::Destroy();

    const auto elapsed =
        std::chrono::duration<double>(std::chrono::steady_clock::now() - start).count();
    const auto measurements = telemetry.Measurements();
    const double neighborFraction =
        measurements ? double(telemetry.NeighborMeasurements()) / measurements : 0.0;
    const auto peakRam = PeakRamKiB();
    std::ofstream summary(output / "summary.csv");
    summary << "measurement_ms,wall_seconds,peak_rss_kib,measurements,neighbor_measurements,"
               "neighbor_fraction,connected_ues,flows,receiving_flows,ho_start,ho_success,ho_error,"
               "min_route_distance_m\n"
            << config.measurementMs << ',' << elapsed << ',' << peakRam << ',' << measurements << ','
            << telemetry.NeighborMeasurements() << ',' << neighborFraction << ','
            << telemetry.ConnectedUes() << ',' << flows.size() << ',' << receiving << ',' << hoStart
            << ',' << hoSuccess << ',' << hoError << ',' << topology.closestRouteDistance << '\n';
    summary.close();
    NS_ABORT_MSG_IF(!summary, "Could not write run metrics");
    std::cout << "measurement_ms=" << config.measurementMs << " measurements=" << measurements
              << " neighbor_fraction=" << neighborFraction << " connected_ues="
              << telemetry.ConnectedUes() << " receiving_flows=" << receiving << '/' << flows.size()
              << " handovers=" << hoStart << '/' << hoSuccess << '/' << hoError
              << " wall_seconds=" << elapsed << " peak_rss_kib=" << peakRam << '\n';
    return 0;
}
