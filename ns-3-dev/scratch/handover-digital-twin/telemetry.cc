/*
 * SPDX-License-Identifier: GPL-2.0-only
 */

#include "telemetry.h"

#include "ns3/mobility-module.h"
#include "ns3/nr-module.h"

#include <iomanip>

using namespace ns3;

namespace hdt
{

Telemetry::Telemetry(const std::filesystem::path& output, Time pingPongThreshold)
    : m_durations(output / "handover-duration.csv"),
      m_pingPong(output / "ping-pong.csv"),
      m_pingPongThreshold(pingPongThreshold),
      m_measurements(output / "measurements.csv"),
      m_grid(output / "grid.csv"),
      m_connections(output / "connections.csv"),
      m_starts(output / "handover-start.csv"),
      m_successes(output / "handover-success.csv"),
      m_errors(output / "handover-error.csv")
{
    Finish();
    m_measurements << "time_ns,imsi,rnti,serving_cell,measured_cell,bwp,is_serving,"
                      "rsrp_dbm,rsrq_db,x_m,y_m,z_m,vx_mps,vy_mps,vz_mps,speed_mps\n";
    m_grid << "time_ns,imsi,serving_cell,measured_cell,bwp,has_report,report_time_ns,age_ns,new_report,"
              "serving_at_report,rsrp_dbm,rsrq_db,x_m,y_m,z_m,vx_mps,vy_mps,vz_mps,speed_mps\n";
    m_connections << "time_ns,imsi,cell,rnti\n";
    m_starts << "time_ns,imsi,source_cell,rnti,target_cell\n";
    m_successes << "time_ns,imsi,cell,rnti\n";
    m_errors << "time_ns,imsi,cell,rnti\n";
    m_durations << "imsi,source_cell,target_cell,start_ns,end_ns,duration_ns\n";
    m_pingPong << "imsi,original_cell,visited_cell,outbound_end_ns,return_end_ns,elapsed_ns\n";
    m_measurements << std::setprecision(12);
    m_grid << std::setprecision(12);
}

void
Telemetry::Attach(const NetDeviceContainer& devices, const NetDeviceContainer& cells)
{
    for (auto it = cells.Begin(); it != cells.End(); ++it)
    {
        auto device = DynamicCast<NrGnbNetDevice>(*it);
        m_cells.emplace(device->GetCellId(), NrHelper::GetGnbPhy(device, 0)->GetBwpId());
    }
    for (auto it = devices.Begin(); it != devices.End(); ++it)
    {
        auto device = DynamicCast<NrUeNetDevice>(*it);
        auto phy = NrHelper::GetUePhy(device, 0);
        const auto imsi = device->GetImsi();
        m_ues.emplace(imsi, Ue{device, phy, {}});
        const bool measurements = phy->TraceConnectWithoutContext(
            "ReportUeMeasurements", MakeCallback(&Telemetry::OnMeasurement, this, imsi));
        auto rrc = device->GetRrc();
        const bool connected = rrc->TraceConnectWithoutContext(
            "ConnectionEstablished", MakeCallback(&Telemetry::OnConnection, this));
        const bool start =
            rrc->TraceConnectWithoutContext("HandoverStart", MakeCallback(&Telemetry::OnStart, this));
        const bool success = rrc->TraceConnectWithoutContext(
            "HandoverEndOk", MakeCallback(&Telemetry::OnSuccess, this));
        const bool error = rrc->TraceConnectWithoutContext(
            "HandoverEndError", MakeCallback(&Telemetry::OnError, this));
        NS_ABORT_MSG_IF(!(measurements && connected && start && success && error),
                        "Could not connect to NR PHY or RRC traces");
    }
}

void
Telemetry::StartGrid(Time interval, Time end)
{
    if (interval < end)
    {
        Simulator::Schedule(interval, &Telemetry::WriteGrid, this, interval, end);
    }
}

void
Telemetry::OnMeasurement(uint64_t imsi,
                         uint16_t rnti,
                         uint16_t cell,
                         double rsrp,
                         double rsrq,
                         bool serving,
                         uint8_t bwp)
{
    auto& ue = m_ues.at(imsi);
    const auto time = Simulator::Now();
    const auto servingCell = ue.phy->GetCellId();
    auto mobility = ue.device->GetNode()->GetObject<MobilityModel>();
    const auto position = mobility->GetPosition();
    const auto velocity = mobility->GetVelocity();
    m_measurements << time.GetNanoSeconds() << ',' << imsi << ',' << rnti << ',' << servingCell
                   << ',' << cell << ',' << +bwp << ',' << serving << ',' << rsrp << ',' << rsrq
                   << ',' << position.x << ',' << position.y << ',' << position.z << ','
                   << velocity.x << ',' << velocity.y << ',' << velocity.z << ','
                   << velocity.GetLength() << '\n';
    ue.last.insert_or_assign({cell, bwp}, Measurement{time, servingCell, rsrp, rsrq, true});
    ++m_measurementCount;
    m_neighborCount += !serving;
}

void
Telemetry::WriteGrid(Time interval, Time end)
{
    const auto time = Simulator::Now();
    for (auto& [imsi, ue] : m_ues)
    {
        auto mobility = ue.device->GetNode()->GetObject<MobilityModel>();
        const auto position = mobility->GetPosition();
        const auto velocity = mobility->GetVelocity();
        const auto serving = ue.phy->GetCellId();
        for (const auto& key : m_cells)
        {
            const auto [cell, bwp] = key;
            m_grid << time.GetNanoSeconds() << ',' << imsi << ',' << serving << ',' << cell << ','
                   << +bwp << ',';
            if (auto it = ue.last.find(key); it != ue.last.end())
            {
                auto& sample = it->second;
                m_grid << "1," << sample.time.GetNanoSeconds() << ','
                       << (time - sample.time).GetNanoSeconds() << ',' << sample.fresh << ','
                       << sample.serving << ',' << sample.rsrp << ',' << sample.rsrq;
                sample.fresh = false;
            }
            else
            {
                m_grid << "0,,,0,,,";
            }
            m_grid << ',' << position.x << ',' << position.y << ',' << position.z << ','
                   << velocity.x << ',' << velocity.y << ',' << velocity.z << ','
                   << velocity.GetLength() << '\n';
        }
    }
    if (m_onGrid)
    {
        m_grid.flush();
        NS_ABORT_MSG_IF(!m_grid, "Could not flush live grid snapshot");
        m_onGrid(static_cast<uint64_t>(m_grid.tellp()));
    }
    if (time + interval < end)
    {
        Simulator::Schedule(interval, &Telemetry::WriteGrid, this, interval, end);
    }
}

void
Telemetry::OnConnection(uint64_t imsi, uint16_t cell, uint16_t rnti)
{
    m_connected.insert(imsi);
    m_connections << Simulator::Now().GetNanoSeconds() << ',' << imsi << ',' << cell << ',' << rnti
                  << '\n';
}

void
Telemetry::OnStart(uint64_t imsi, uint16_t source, uint16_t rnti, uint16_t target)
{
    ++m_startCount;
    m_pending.insert_or_assign(imsi, Transition{source, target, Simulator::Now()});
    m_starts << Simulator::Now().GetNanoSeconds() << ',' << imsi << ',' << source << ',' << rnti
             << ',' << target << '\n';
}

void
Telemetry::OnSuccess(uint64_t imsi, uint16_t cell, uint16_t rnti)
{
    ++m_successCount;
    const auto now = Simulator::Now();
    auto pending = m_pending.extract(imsi);
    if (!pending.empty() && pending.mapped().target == cell)
    {
        const auto& [source, target, start] = pending.mapped();
        m_durations << imsi << ',' << source << ',' << target << ',' << start.GetNanoSeconds() << ','
                    << now.GetNanoSeconds() << ',' << (now - start).GetNanoSeconds() << '\n';

        const auto previous = m_completed.find(imsi);
        if (m_pingPongThreshold.IsStrictlyPositive() && previous != m_completed.end())
        {
            const auto& outbound = previous->second;
            const auto elapsed = now - outbound.time;
            if (outbound.source == target && outbound.target == source &&
                elapsed <= m_pingPongThreshold)
            {
                m_pingPong << imsi << ',' << target << ',' << source << ','
                           << outbound.time.GetNanoSeconds() << ',' << now.GetNanoSeconds() << ','
                           << elapsed.GetNanoSeconds() << '\n';
            }
        }
        m_completed.insert_or_assign(imsi, Transition{source, target, now});
    }
    else
    {
        m_completed.erase(imsi);
    }
    m_successes << Simulator::Now().GetNanoSeconds() << ',' << imsi << ',' << cell << ',' << rnti
                << '\n';
}

void
Telemetry::OnError(uint64_t imsi, uint16_t cell, uint16_t rnti)
{
    ++m_errorCount;
    m_pending.erase(imsi);
    m_completed.erase(imsi);
    m_errors << Simulator::Now().GetNanoSeconds() << ',' << imsi << ',' << cell << ',' << rnti
             << '\n';
}

uint64_t
Telemetry::Measurements() const
{
    return m_measurementCount;
}

uint64_t
Telemetry::NeighborMeasurements() const
{
    return m_neighborCount;
}

std::size_t
Telemetry::ConnectedUes() const
{
    return m_connected.size();
}

std::tuple<uint64_t, uint64_t, uint64_t>
Telemetry::Handovers() const
{
    return {m_startCount, m_successCount, m_errorCount};
}

void
Telemetry::Finish()
{
    for (auto* stream : {&m_measurements, &m_grid, &m_connections, &m_starts, &m_successes,
                         &m_errors, &m_durations, &m_pingPong})
    {
        stream->flush();
        NS_ABORT_MSG_IF(!*stream, "Could not write a telemetry CSV");
    }
}

} // namespace hdt
