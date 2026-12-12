/*
 * SPDX-License-Identifier: GPL-2.0-only
 */

#ifndef HANDOVER_DIGITAL_TWIN_TELEMETRY_H
#define HANDOVER_DIGITAL_TWIN_TELEMETRY_H

#include "ns3/net-device-container.h"
#include "ns3/nstime.h"
#include "ns3/ptr.h"

#include <cstdint>
#include <filesystem>
#include <fstream>
#include <functional>
#include <map>
#include <set>
#include <tuple>
#include <utility>

namespace ns3
{
class NrUeNetDevice;
class NrUePhy;
}

namespace hdt
{

/** Collect PHY measurement events independently of the regular output grid. */
class Telemetry
{
  public:
    /**
     * Open the CSV streams.
     * @param output Existing directory for CSV files
     * @param pingPongThreshold Maximum separation between reverse completions
     */
    Telemetry(const std::filesystem::path& output, ns3::Time pingPongThreshold);

    /**
     * Subscribe to the UE PHY and RRC traces used by the experiment.
     * @param devices NR UE devices
     * @param cells gNB devices on the shared BWP
     */
    void Attach(const ns3::NetDeviceContainer& devices, const ns3::NetDeviceContainer& cells);

    /**
     * Schedule the first regularly spaced snapshot.
     * @param interval Output interval
     * @param end Exclusive end time
     */
    void StartGrid(ns3::Time interval, ns3::Time end);

    /** @param callback Called after each complete, flushed grid snapshot. */
    void SetGridCallback(std::function<void(uint64_t)> callback)
    {
        m_onGrid = std::move(callback);
    }

    /** @return Total PHY measurement rows */
    uint64_t Measurements() const;

    /** @return PHY measurement rows for neighbor cells */
    uint64_t NeighborMeasurements() const;

    /** @return UEs with a ConnectionEstablished event */
    std::size_t ConnectedUes() const;

    /** @return Handover start, success and error counts in that order */
    std::tuple<uint64_t, uint64_t, uint64_t> Handovers() const;

    /** Flush CSV streams and check write errors. */
    void Finish();

  private:
    /** Last genuine PHY measurement for a UE, cell and BWP. */
    struct Measurement
    {
        ns3::Time time;     ///< PHY window report time
        uint16_t serving;   ///< Serving cell at report time
        double rsrp;       ///< RSRP in dBm
        double rsrq;       ///< RSRQ in dB
        bool fresh;        ///< This report has yet to appear on the output grid
    };

    /** PHY and identity information for one monitored UE. */
    struct Ue
    {
        ns3::Ptr<ns3::NrUeNetDevice> device; ///< Device providing IMSI and mobility
        ns3::Ptr<ns3::NrUePhy> phy;          ///< PHY providing the current serving cell
        std::map<std::pair<uint16_t, uint8_t>, Measurement> last; ///< Latest reports by cell/BWP
    };

    /**
     * Write an actual PHY report and remember the latest sample.
     * @param imsi UE identity supplied by the trace binding
     * @param rnti RRC connection identity
     * @param cell Measured cell ID
     * @param rsrp Measured RSRP in dBm
     * @param rsrq Measured RSRQ in dB
     * @param serving Whether the measured cell is serving
     * @param bwp Measured BWP ID
     */
    void OnMeasurement(uint64_t imsi, uint16_t rnti, uint16_t cell, double rsrp, double rsrq,
                       bool serving, uint8_t bwp);

    /**
     * Record a connection establishment.
     * @param imsi UE identity
     * @param cell Serving cell ID
     * @param rnti Connection identity
     */
    void OnConnection(uint64_t imsi, uint16_t cell, uint16_t rnti);

    /**
     * @param imsi UE identity
     * @param source Source cell ID
     * @param rnti Connection identity
     * @param target Target cell ID
     */
    void OnStart(uint64_t imsi, uint16_t source, uint16_t rnti, uint16_t target);

    /**
     * Record the handover outcome from the UE.
     * @param imsi UE identity
     * @param cell Reported cell ID
     * @param rnti Connection identity
     */
    void OnSuccess(uint64_t imsi, uint16_t cell, uint16_t rnti);

    /**
     * Record the handover outcome from the UE.
     * @param imsi UE identity
     * @param cell Reported cell ID
     * @param rnti Connection identity
     */
    void OnError(uint64_t imsi, uint16_t cell, uint16_t rnti);

    /**
     * Write the regular snapshot and schedule the next one.
     * @param interval Output interval
     * @param end Exclusive end time
     */
    void WriteGrid(ns3::Time interval, ns3::Time end);

    /** Source, destination and timestamp of one handover event. */
    struct Transition
    {
        uint16_t source; ///< Source cell
        uint16_t target; ///< Target cell
        ns3::Time time;  ///< Event time
    };

    std::ofstream m_durations;          ///< Paired successful handovers
    std::ofstream m_pingPong;           ///< Consecutive reverse successful handovers
    ns3::Time m_pingPongThreshold;      ///< Maximum time between reverse completions
    std::map<uint64_t, Transition> m_pending; ///< Most recent start per IMSI
    std::map<uint64_t, Transition> m_completed; ///< Most recent paired success per IMSI
    std::ofstream m_measurements;       ///< Event-based PHY output
    std::function<void(uint64_t)> m_onGrid;     ///< Optional synchronized observation barrier
    std::ofstream m_grid;               ///< Regular snapshots of last observed measurements
    std::ofstream m_connections;        ///< Connection establishment events
    std::ofstream m_starts;             ///< Handover starts
    std::ofstream m_successes;          ///< Handover successes
    std::ofstream m_errors;             ///< Handover errors
    std::map<uint64_t, Ue> m_ues;        ///< Monitored UEs keyed by IMSI
    std::set<std::pair<uint16_t, uint8_t>> m_cells; ///< Cell and BWP pairs for regular output
    std::set<uint64_t> m_connected;     ///< UEs with connection establishment events
    uint64_t m_measurementCount{};      ///< Number of event-based measurement rows
    uint64_t m_neighborCount{};         ///< Number of event-based neighbor rows
    uint64_t m_startCount{};            ///< Number of handover starts
    uint64_t m_successCount{};          ///< Number of handover successes
    uint64_t m_errorCount{};            ///< Number of handover errors
};

} // namespace hdt

#endif
