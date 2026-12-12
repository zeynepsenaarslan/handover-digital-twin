/*
 * SPDX-License-Identifier: GPL-2.0-only
 */

#ifndef HANDOVER_DIGITAL_TWIN_QUALITY_METRICS_H
#define HANDOVER_DIGITAL_TWIN_QUALITY_METRICS_H

#include "ns3/net-device-container.h"
#include "ns3/nstime.h"
#include "ns3/nr-rrc-sap.h"

#include <filesystem>
#include <fstream>
#include <map>
#include <set>
#include <vector>

namespace ns3
{
class Address;
class Packet;
class SfnSf;
}

namespace hdt
{

struct TrafficFlow;

/** Record PHY quality, resource usage and application delivery. */
class QualityMetrics
{
  public:
    /** Publish recorded PRB slots up to the live barrier. */
    uint64_t FlushSlots()
    {
        m_slots.flush();
        return static_cast<uint64_t>(m_slots.tellp());
    }

    /** Open metric files under @p output. */
    explicit QualityMetrics(const std::filesystem::path& output);

    /** Attach single-BWP PHY traces to @p ues and @p gnbs. */
    void AttachRadio(const ns3::NetDeviceContainer& ues, const ns3::NetDeviceContainer& gnbs);

    /** Subscribe to packet receptions for each element of @p flows. */
    void AttachTraffic(const std::vector<TrafficFlow>& flows);

    /** Write per-flow aggregates at @p stop for @p flows using fixed @p packetSize datagrams. */
    void Finish(ns3::Time stop, const std::vector<TrafficFlow>& flows, uint32_t packetSize);

  private:
    /** Export quantized RSRP from a measurement report delivered to the gNB RRC. */
    void OnRrcReport(uint64_t imsi, uint16_t cell, uint16_t rnti,
                     ns3::NrRrcSap::MeasurementReport report);

    /** Record one serving-cell DL data SINR sample. */
    void OnSinr(uint64_t imsi, uint16_t cell, uint16_t rnti, double sinr, uint16_t bwp);

    /** Record the PHY slot-level resource allocation. */
    void OnSlot(const ns3::SfnSf& slot, uint32_t scheduled, uint32_t used,
                uint32_t usedSymbols, uint32_t rb, uint32_t symbols, uint16_t bwp, uint16_t cell);

    /** Decode the original sequence and transmission timestamp on packet reception. */
    void OnPacket(std::size_t flow, ns3::Ptr<const ns3::Packet> packet, const ns3::Address& from);

    /** Reception state for a single traffic flow. */
    struct Delivery
    {
        uint64_t imsi{};              ///< UE identity
        const char* direction{};      ///< Traffic direction
        std::set<uint32_t> sequences; ///< Unique received application sequences
        uint64_t bytes{};             ///< Bytes received excluding duplicates
        double delayNs{};             ///< Sum of delays of unique packets in ns
    };

    std::ofstream m_rrc;               ///< Quantized gNB RRC reports
    std::ofstream m_sinr;              ///< Event-level DL SINR
    std::ofstream m_slots;             ///< Slot-level resource allocation
    std::ofstream m_packets;           ///< Received packet events
    std::ofstream m_qos;               ///< End-of-run application aggregates
    std::vector<Delivery> m_delivery;  ///< Delivery state indexed by flow index
};

} // namespace hdt

#endif
