/*
 * SPDX-License-Identifier: GPL-2.0-only
 */

#include "traffic.h"

#include "experiment-config.h"

#include "ns3/applications-module.h"
#include "ns3/core-module.h"
#include "ns3/nr-ue-net-device.h"

#include <algorithm>
#include <cmath>
#include <fstream>
#include <iomanip>
#include <sstream>
#include <limits>

using namespace ns3;

namespace hdt
{

namespace
{

/**
 * Resolve per-UE UDP intervals using the common interval as the fallback.
 * @param config Experiment configuration
 * @param count Number of UE devices
 * @return Interval by UE creation index
 */
std::vector<Time>
DemandIntervals(const ExperimentConfig& config, uint32_t count)
{
    std::vector<Time> intervals(count, Seconds(config.packetIntervalMs / 1000));
    if (config.trafficDemandFile.empty())
    {
        return intervals;
    }
    std::ifstream file(config.trafficDemandFile);
    std::string line;
    NS_ABORT_MSG_IF(!std::getline(file, line), "Missing traffic demand file or header");
    if (!line.empty() && line.back() == '\r')
    {
        line.pop_back();
    }
    NS_ABORT_MSG_IF(line != "ue_index,interval_ms", "Invalid traffic demand header");
    std::vector<bool> seen(count);
    while (std::getline(file, line))
    {
        if (line.find_first_not_of(" \t\r") == std::string::npos)
        {
            continue;
        }
        std::istringstream fields(line);
        uint32_t index;
        char separator;
        double ms;
        std::string trailing;
        NS_ABORT_MSG_IF(!(fields >> index >> separator >> ms) || separator != ',' ||
                            (fields >> trailing) || index >= count || seen[index] ||
                            !std::isfinite(ms) || ms <= 0,
                        "Invalid or duplicate traffic demand row: " << line);
        const auto interval = Seconds(ms / 1000);
        NS_ABORT_MSG_IF(!interval.IsStrictlyPositive(), "Traffic interval below time resolution");
        seen[index] = true;
        intervals[index] = interval;
    }
    NS_ABORT_MSG_IF(!file.eof(), "Could not read traffic demand file");
    return intervals;
}

} // namespace

std::vector<TrafficFlow>
InstallTraffic(const ExperimentConfig& config,
               const NetDeviceContainer& devices,
               const Ipv4InterfaceContainer& addresses,
               Ptr<Node> host,
               Ipv4Address hostAddress,
               const std::filesystem::path& output)
{
    std::vector<TrafficFlow> flows;
    if (config.traffic == "none")
    {
        return flows;
    }

    const auto intervals = DemandIntervals(config, devices.GetN());
    std::ofstream demand(output / "traffic-demand.csv");
    demand << std::setprecision(17)
           << "ue_index,imsi,direction,start_ns,interval_ns,packet_bytes,nominal_bps\n";
    auto random = CreateObject<UniformRandomVariable>();
    random->SetStream(2);
    for (uint32_t i = 0; i < devices.GetN(); ++i)
    {
        const auto interval = intervals.at(i);
        const double jitterLimit =
            std::min(interval.GetSeconds(), (config.duration - config.trafficStart) / 2);
        const auto device = DynamicCast<NrUeNetDevice>(devices.Get(i));
        const auto ue = device->GetNode();
        const auto start = Seconds(config.trafficStart + random->GetValue(0, jitterLimit));

        const auto install = [&](const char* direction,
                                 Ptr<Node> source,
                                 Ptr<Node> destination,
                                 Ipv4Address address,
                                 uint16_t port) {
            PacketSinkHelper sink("ns3::UdpSocketFactory",
                                  InetSocketAddress(Ipv4Address::GetAny(), port));
            auto sinks = sink.Install(destination);
            sinks.Start(Seconds(0));

            UdpClientHelper client(address, port);
            client.SetAttribute("MaxPackets", UintegerValue(std::numeric_limits<uint32_t>::max()));
            client.SetAttribute("Interval", TimeValue(interval));
            client.SetAttribute("PacketSize", UintegerValue(config.packetSize));
            auto clients = client.Install(source);
            clients.Start(start);
            demand << i << ',' << device->GetImsi() << ',' << direction << ','
                   << start.GetNanoSeconds() << ',' << interval.GetNanoSeconds() << ','
                   << config.packetSize << ',' << 8.0 * config.packetSize / interval.GetSeconds()
                   << '\n';
            flows.push_back({device->GetImsi(),
                             direction,
                             start,
                             DynamicCast<UdpClient>(clients.Get(0)),
                             DynamicCast<PacketSink>(sinks.Get(0))});
        };

        if (config.traffic == "dl" || config.traffic == "both")
        {
            install("dl", host, ue, addresses.GetAddress(i), 9000);
        }
        if (config.traffic == "ul" || config.traffic == "both")
        {
            NS_ABORT_MSG_IF(i > 55534, "Too many unique UL ports");
            install("ul", ue, host, hostAddress, 10001 + i);
        }
    }
    demand.close();
    NS_ABORT_MSG_IF(!demand, "Could not write traffic demand provenance");
    return flows;
}

uint32_t
WriteTraffic(std::ostream& output, const std::vector<TrafficFlow>& flows)
{
    output << "imsi,direction,tx_bytes,rx_bytes\n";
    uint32_t receiving = 0;
    for (const auto& flow : flows)
    {
        const auto bytes = flow.receiver->GetTotalRx();
        output << flow.imsi << ',' << flow.direction << ',' << flow.sender->GetTotalTx() << ','
               << bytes << '\n';
        receiving += bytes > 0;
    }
    return receiving;
}

} // namespace hdt
