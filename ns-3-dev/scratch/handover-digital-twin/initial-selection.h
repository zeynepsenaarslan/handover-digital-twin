/*
 * SPDX-License-Identifier: GPL-2.0-only
 */

#ifndef HDT_INITIAL_SELECTION_H
#define HDT_INITIAL_SELECTION_H

#include "ns3/net-device-container.h"

#include <filesystem>

namespace ns3
{
class NrHelper;
}

namespace hdt
{
struct ExperimentConfig;

/**
 * Attach UEs using the configured policy and optionally record initial candidate scores.
 * @param config Experiment settings
 * @param nr Installed NR helper
 * @param ues UE devices, retained by the caller through deferred attachment
 * @param gnbs Candidate devices on the common channel
 * @param output Run output directory
 */
void AttachInitial(const ExperimentConfig& config,
                   ns3::Ptr<ns3::NrHelper> nr,
                   const ns3::NetDeviceContainer& ues,
                   const ns3::NetDeviceContainer& gnbs,
                   const std::filesystem::path& output);
}
#endif
