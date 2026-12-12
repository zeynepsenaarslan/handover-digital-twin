/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef HDT_RADIO_ENVIRONMENT_H
#define HDT_RADIO_ENVIRONMENT_H

#include "ns3/net-device-container.h"
#include "ns3/node-container.h"

#include <filesystem>

namespace ns3
{
class SpectrumChannel;
}

namespace hdt
{
struct ExperimentConfig;

/** Install configured building boxes and mobility metadata for all radio nodes. */
void InstallBuildings(const ExperimentConfig& config,
                      const ns3::NodeContainer& gnbs,
                      const ns3::NodeContainer& ues,
                      const std::filesystem::path& output);

/** Configure optional observation or independent link attenuation on the shared channel. */
void ConfigureEnvironment(const ExperimentConfig& config,
                          ns3::Ptr<ns3::SpectrumChannel> channel,
                          const ns3::NetDeviceContainer& gnbs,
                          const ns3::NetDeviceContainer& ues,
                          const std::filesystem::path& output);
}
#endif
