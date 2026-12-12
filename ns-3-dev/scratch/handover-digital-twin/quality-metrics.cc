/*
 * SPDX-License-Identifier: GPL-2.0-only
 */

#include "quality-metrics.h"

#include "traffic.h"

#include "ns3/nr-module.h"
#include "ns3/seq-ts-header.h"

#include <cmath>
#include <iomanip>

using namespace ns3;

namespace hdt
{

QualityMetrics::QualityMetrics(const std::filesystem::path& output)
    : m_rrc(output / "rrc-measurements.csv"),
      m_sinr(output / "dl-sinr.csv"),
      m_slots(output / "prb-slots.csv"),
      m_packets(output / "packet-rx.csv"),
      m_qos(output / "qos.csv")
{
    NS_ABORT_MSG_IF(!m_rrc || !m_sinr || !m_slots || !m_packets || !m_qos, "Could not open quality metrics");
    m_rrc << "time_ns,imsi,serving_cell,rnti,measurement_id,measured_cell,rsrp_code,rsrp_dbm_encoded\n";
    m_sinr << "time_ns,imsi,serving_cell,rnti,bwp,sinr_linear,sinr_db\n";
    m_slots << "time_ns,slot,cell,bwp,scheduled_rntis,used_prb_symbols,used_symbols,"
               "available_prbs,available_symbols,available_prb_symbols,utilization\n";
    m_packets << "imsi,direction,sequence,tx_time_ns,rx_time_ns,delay_ns,bytes,duplicate\n";
    m_qos << "imsi,direction,window_start_ns,window_end_ns,tx_packets,unique_rx_packets,"
             "undelivered_packets,undelivered_ratio,rx_throughput_bps,mean_delay_ns\n";
    m_sinr << std::setprecision(12);
    m_slots << std::setprecision(12);
    m_qos << std::setprecision(12);
}

void
QualityMetrics::AttachRadio(const NetDeviceContainer& ues, const NetDeviceContainer& gnbs)
{
    for (auto it = ues.Begin(); it != ues.End(); ++it)
    {
        const auto imsi = DynamicCast<NrUeNetDevice>(*it)->GetImsi();
        const bool connected = NrHelper::GetUePhy(*it, 0)->TraceConnectWithoutContext(
            "DlDataSinr", MakeCallback(&QualityMetrics::OnSinr, this, imsi));
        NS_ABORT_MSG_IF(!connected, "Could not connect DlDataSinr");
    }
    for (auto it = gnbs.Begin(); it != gnbs.End(); ++it)
    {
        const bool connected = NrHelper::GetGnbPhy(*it, 0)->TraceConnectWithoutContext(
            "SlotDataStats", MakeCallback(&QualityMetrics::OnSlot, this));
        NS_ABORT_MSG_IF(!connected, "Could not connect SlotDataStats");
        const auto gnb = DynamicCast<NrGnbNetDevice>(*it);
        const bool rrc = gnb->GetRrc()->TraceConnectWithoutContext(
            "RecvMeasurementReport", MakeCallback(&QualityMetrics::OnRrcReport, this));
        NS_ABORT_MSG_IF(!rrc, "Could not connect RecvMeasurementReport");
    }
}

void
QualityMetrics::AttachTraffic(const std::vector<TrafficFlow>& flows)
{
    for (const auto& flow : flows)
    {
        const std::size_t index = m_delivery.size();
        m_delivery.push_back({flow.imsi, flow.direction, {}, 0, 0});
        const bool connected = flow.receiver->TraceConnectWithoutContext(
            "Rx", MakeCallback(&QualityMetrics::OnPacket, this, index));
        NS_ABORT_MSG_IF(!connected, "Could not connect PacketSink Rx");
    }
}

void
QualityMetrics::OnRrcReport(uint64_t imsi,
                            uint16_t cell,
                            uint16_t rnti,
                            NrRrcSap::MeasurementReport report)
{
    const auto& results = report.measResults;
    const auto now = Simulator::Now().GetNanoSeconds();
    const auto write = [&](uint16_t measured, uint8_t range) {
        m_rrc << now << ',' << imsi << ',' << cell << ',' << rnti << ',' << +results.measId << ','
              << measured << ',' << +range << ','
              << nr::EutranMeasurementMapping::RsrpRange2Dbm(range) << '\n';
    };
    write(cell, results.measResultPCell.rsrpResult);
    for (const auto& neighbor : results.measResultListEutra)
    {
        if (neighbor.haveRsrpResult)
        {
            write(neighbor.physCellId, neighbor.rsrpResult);
        }
    }
}

void
QualityMetrics::OnSinr(uint64_t imsi, uint16_t cell, uint16_t rnti, double sinr, uint16_t bwp)
{
    m_sinr << Simulator::Now().GetNanoSeconds() << ',' << imsi << ',' << cell << ',' << rnti << ','
           << bwp << ',';
    if (std::isfinite(sinr) && sinr >= 0)
    {
        m_sinr << sinr;
    }
    m_sinr << ',';
    if (std::isfinite(sinr) && sinr > 0)
    {
        m_sinr << 10 * std::log10(sinr);
    }
    m_sinr << '\n';
}

void
QualityMetrics::OnSlot(const SfnSf& slot,
                       uint32_t scheduled,
                       uint32_t used,
                       uint32_t usedSymbols,
                       uint32_t rb,
                       uint32_t symbols,
                       uint16_t bwp,
                       uint16_t cell)
{
    const uint64_t capacity = uint64_t(rb) * symbols;
    m_slots << Simulator::Now().GetNanoSeconds() << ',' << slot.Normalize() << ',' << cell << ','
            << bwp << ',' << scheduled << ',' << used << ',' << usedSymbols << ',' << rb << ','
            << symbols << ',' << capacity << ',';
    if (capacity > 0)
    {
        m_slots << double(used) / capacity;
    }
    m_slots << '\n';
}

void
QualityMetrics::OnPacket(std::size_t flow, Ptr<const Packet> packet, const Address&)
{
    auto& delivery = m_delivery.at(flow);
    SeqTsHeader header;
    NS_ABORT_MSG_IF(packet->GetSize() < header.GetSerializedSize(), "Missing UDP SeqTsHeader");
    packet->PeekHeader(header);
    const auto now = Simulator::Now();
    const auto delay = now - header.GetTs();
    const bool unique = delivery.sequences.insert(header.GetSeq()).second;
    if (unique)
    {
        delivery.bytes += packet->GetSize();
        delivery.delayNs += delay.GetNanoSeconds();
    }
    m_packets << delivery.imsi << ',' << delivery.direction << ',' << header.GetSeq() << ','
              << header.GetTs().GetNanoSeconds() << ',' << now.GetNanoSeconds() << ','
              << delay.GetNanoSeconds() << ',' << packet->GetSize() << ',' << !unique << '\n';
}

void
QualityMetrics::Finish(Time stop, const std::vector<TrafficFlow>& flows, uint32_t packetSize)
{
    for (std::size_t i = 0; i < flows.size(); ++i)
    {
        const auto& flow = flows.at(i);
        const auto& delivery = m_delivery.at(i);
        const auto sent = flow.sender->GetTotalTx() / packetSize;
        const auto received = delivery.sequences.size();
        NS_ABORT_MSG_IF(received > sent, "More unique UDP receptions than accepted sends");
        m_qos << flow.imsi << ',' << flow.direction << ',' << flow.start.GetNanoSeconds() << ','
              << stop.GetNanoSeconds() << ',' << sent << ',' << received << ',' << sent - received
              << ',';
        if (sent > 0)
        {
            m_qos << double(sent - received) / sent;
        }
        m_qos << ',';
        if (stop > flow.start)
        {
            m_qos << 8.0 * delivery.bytes / (stop - flow.start).GetSeconds();
        }
        m_qos << ',';
        if (received > 0)
        {
            m_qos << delivery.delayNs / received;
        }
        m_qos << '\n';
    }
    for (auto* stream : {&m_rrc, &m_sinr, &m_slots, &m_packets, &m_qos})
    {
        stream->flush();
        NS_ABORT_MSG_IF(!*stream, "Could not write quality metrics");
    }
}

} // namespace hdt
