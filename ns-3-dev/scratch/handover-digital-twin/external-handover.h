/*
 * SPDX-License-Identifier: GPL-2.0-only
 */

#ifndef HANDOVER_DIGITAL_TWIN_EXTERNAL_HANDOVER_H
#define HANDOVER_DIGITAL_TWIN_EXTERNAL_HANDOVER_H

#include "ns3/net-device-container.h"
#include "ns3/nr-helper.h"

#include <filesystem>
#include <functional>

namespace hdt
{

/**
 * Validate and schedule an open-loop handover file on the simulator thread.
 * @param input Decision CSV
 * @param output Directory for decisions and lifecycle events
 * @param helper Configured NR helper with EPC and X2
 * @param ues Scenario UE devices
 * @param gnbs Scenario gNB devices
 * @param stop Simulation stop time
 * @return Finalizer to call after Run and keep alive until Destroy
 */
std::function<void()> ScheduleExternalHandovers(const std::filesystem::path& input,
                               const std::filesystem::path& output,
                               ns3::Ptr<ns3::NrHelper> helper,
                               const ns3::NetDeviceContainer& ues,
                               const ns3::NetDeviceContainer& gnbs,
                               ns3::Time stop);

/** Live observation callback and finalizer owned by the scenario. */
struct LiveHandover
{
    std::function<void(uint64_t, uint64_t)> observe; ///< Synchronous wall-time observation exchange
    std::function<void()> finish;  ///< Close observation and handover logs before Destroy
};

/**
 * Create a barrier-driven controller that uses the same handover validation as CSV input.
 * @param socket Unix domain socket path
 * @param output Scenario output directory
 * @param helper NR helper
 * @param ues UE devices
 * @param gnbs gNB devices
 * @param stop Simulation end
 * @param delay Additional experimental simulated delay
 * @param timeoutMs Wall timeout per barrier
 * @return Barrier and finalizer callbacks
 */
LiveHandover MakeLiveHandover(const std::filesystem::path& socket,
                              const std::filesystem::path& output,
                              ns3::Ptr<ns3::NrHelper> helper,
                              const ns3::NetDeviceContainer& ues,
                              const ns3::NetDeviceContainer& gnbs,
                              ns3::Time stop,
                              ns3::Time delay,
                              uint32_t timeoutMs);

} // namespace hdt

#endif
