/*
 * SPDX-License-Identifier: GPL-2.0-only
 */

#ifndef HANDOVER_DIGITAL_TWIN_TOPOLOGY_H
#define HANDOVER_DIGITAL_TWIN_TOPOLOGY_H

#include "ns3/node-container.h"
#include "ns3/vector.h"

#include <vector>

namespace hdt
{

struct ExperimentConfig;

/** Hexagonal site layout, sector bearings and mobile terminals. */
struct Topology
{
    ns3::NodeContainer gnbs;              ///< One node per sector
    ns3::NodeContainer ues;               ///< Mobile terminals
    std::vector<ns3::Vector> sites;        ///< Site centers ordered by ring
    std::vector<double> bearings;         ///< Sector azimuths in radians
    double closestRouteDistance{};       ///< Minimum planned horizontal separation in meters
};

/**
 * Build sites and piecewise-linear UE routes using independent RNG streams.
 * @param config Experiment parameters
 * @return Nodes with their mobility models and sector bearings
 */
Topology BuildTopology(const ExperimentConfig& config);

} // namespace hdt

#endif
