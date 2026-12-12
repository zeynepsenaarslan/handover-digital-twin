/*
 * SPDX-License-Identifier: GPL-2.0-only
 */

#ifndef HANDOVER_DIGITAL_TWIN_TRAFFIC_H
#define HANDOVER_DIGITAL_TWIN_TRAFFIC_H

#include "ns3/ipv4-interface-container.h"
#include "ns3/net-device-container.h"
#include "ns3/packet-sink.h"
#include "ns3/udp-client.h"

#include <cstdint>
#include <filesystem>
#include <ostream>
#include <vector>

namespace hdt
{

struct ExperimentConfig;

/** Application counters for one UE and one traffic direction. */
struct TrafficFlow
{
    uint64_t imsi;                     ///< UE identity
    const char* direction;             ///< dl or ul
    ns3::Time start;                   ///< Application start time
    ns3::Ptr<ns3::UdpClient> sender;   ///< Traffic generator
    ns3::Ptr<ns3::PacketSink> receiver; ///< Application receiver
};

/**
 * Install staggered UDP flows on the EPC path.
 * @param config Experiment parameters
 * @param devices NR UE devices
 * @param addresses UE IP interfaces
 * @param host Remote endpoint
 * @param hostAddress Remote endpoint address
 * @param output Run output directory
 * @return Objects providing per-flow counters
 */
std::vector<TrafficFlow> InstallTraffic(const ExperimentConfig& config,
                                       const ns3::NetDeviceContainer& devices,
                                       const ns3::Ipv4InterfaceContainer& addresses,
                                       ns3::Ptr<ns3::Node> host,
                                       ns3::Ipv4Address hostAddress,
                                       const std::filesystem::path& output);

/**
 * Export application counters.
 * @param output Destination stream
 * @param flows UDP flows to report
 * @return Number of flows with received application bytes
 */
uint32_t WriteTraffic(std::ostream& output, const std::vector<TrafficFlow>& flows);

} // namespace hdt

#endif
