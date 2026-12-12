/*
 * SPDX-License-Identifier: GPL-2.0-only
 */

#include "topology.h"

#include "experiment-config.h"

#include "ns3/mobility-module.h"

#include <algorithm>
#include <array>
#include <cmath>
#include <limits>
#include <numbers>
#include <utility>

using namespace ns3;

namespace hdt
{

namespace
{

/**
 * Calculate the closest horizontal separation from a point to a route segment.
 * @param a Segment start
 * @param b Segment end
 * @param point Point to compare against
 * @return Minimum separation in meters
 */
double
SegmentDistance(Vector a, Vector b, Vector point)
{
    const double dx = b.x - a.x;
    const double dy = b.y - a.y;
    const double lengthSquared = dx * dx + dy * dy;
    if (lengthSquared > 0)
    {
        const double projection =
            ((point.x - a.x) * dx + (point.y - a.y) * dy) / lengthSquared;
        const double fraction = std::clamp(projection, 0.0, 1.0);
        a.x += fraction * dx;
        a.y += fraction * dy;
    }
    return std::hypot(a.x - point.x, a.y - point.y);
}

/**
 * Calculate the shortest horizontal distance between a route segment and any gNB.
 * @param from Segment start
 * @param to Segment end
 * @param gnbs gNB antenna positions
 * @return Minimum separation in meters
 */
double
ClosestGnb(Vector from, Vector to, const std::vector<Vector>& gnbs)
{
    double distance = std::numeric_limits<double>::infinity();
    for (const auto& gnb : gnbs)
    {
        distance = std::min(distance, SegmentDistance(from, to, gnb));
    }
    return distance;
}

} // namespace

Topology
BuildTopology(const ExperimentConfig& config)
{
    constexpr double pi = std::numbers::pi;
    Topology topology;
    topology.sites.emplace_back(0, 0, config.gnbHeight);
    constexpr std::array<std::pair<int, int>, 6> edges{
        {{1, 0}, {1, -1}, {0, -1}, {-1, 0}, {-1, 1}, {0, 1}}};
    for (int ring = 1; topology.sites.size() < config.sites; ++ring)
    {
        int q = -ring;
        int r = ring;
        for (const auto& [dq, dr] : edges)
        {
            for (int step = 0; step < ring && topology.sites.size() < config.sites; ++step)
            {
                topology.sites.emplace_back(config.isd * (q + 0.5 * r),
                                            config.isd * std::sqrt(3.0) * 0.5 * r,
                                            config.gnbHeight);
                q += dq;
                r += dr;
            }
        }
    }

    std::vector<Vector> gnbPositions;
    auto positionAllocator = CreateObject<ListPositionAllocator>();
    for (const auto& site : topology.sites)
    {
        for (uint32_t sector = 0; sector < config.sectors; ++sector)
        {
            const double bearing = std::remainder(2 * pi * sector / config.sectors, 2 * pi);
            // Separate antenna positions within a site for the propagation geometry.
            const double offset = config.sectors == 3 ? 1.0 : 0.0;
            Vector antenna(site.x + offset * std::cos(bearing),
                           site.y + offset * std::sin(bearing),
                           site.z);
            gnbPositions.push_back(antenna);
            positionAllocator->Add(antenna);
            topology.bearings.push_back(bearing);
        }
    }
    topology.gnbs.Create(gnbPositions.size());
    MobilityHelper gnbMobility;
    gnbMobility.SetPositionAllocator(positionAllocator);
    gnbMobility.SetMobilityModel("ns3::ConstantPositionMobilityModel");
    gnbMobility.Install(topology.gnbs);

    topology.ues.Create(config.ues);
    auto random = CreateObject<UniformRandomVariable>();
    random->SetStream(1);
    topology.closestRouteDistance = std::numeric_limits<double>::infinity();
    const double radius = config.isd / std::sqrt(3.0);
    for (uint32_t i = 0; i < config.ues; ++i)
    {
        const Vector site = topology.sites.at(i % config.sites);
        Vector position;
        double clearance = 0;
        for (uint32_t trial = 0; trial < 2000 && clearance < config.minDistance; ++trial)
        {
            const double angle = random->GetValue(0, 2 * pi);
            const double distance = radius * std::sqrt(random->GetValue());
            position = Vector(site.x + distance * std::cos(angle),
                              site.y + distance * std::sin(angle),
                              config.ueHeight);
            clearance = ClosestGnb(position, position, gnbPositions);
        }
        NS_ABORT_MSG_IF(clearance < config.minDistance, "Could not place a UE outside gNB guards");

        auto mobility = CreateObject<WaypointMobilityModel>();
        topology.ues.Get(i)->AggregateObject(mobility);
        mobility->AddWaypoint(Waypoint(Seconds(0), position));
        const double speed = random->GetValue(config.minSpeed, config.maxSpeed);

        // Keep individual legs straight and bounded, retaining the same speed at turns.
        double elapsed = config.stationarySeconds;
        if (Seconds(elapsed).IsStrictlyPositive())
        {
            mobility->AddWaypoint(Waypoint(Seconds(elapsed), position));
        }
        while (elapsed < config.duration)
        {
            const double step = std::min(config.duration - elapsed, config.isd / (5 * speed));
            double length = step * speed;
            Vector next;
            clearance = 0;
            for (uint32_t trial = 0; trial < 3000 && clearance < config.minDistance; ++trial)
            {
                if (trial > 0 && trial % 100 == 0)
                {
                    length /= 2;
                }
                const double angle = random->GetValue(0, 2 * pi);
                next = Vector(position.x + length * std::cos(angle),
                              position.y + length * std::sin(angle),
                              config.ueHeight);
                const bool inside = std::any_of(
                    topology.sites.begin(), topology.sites.end(), [&](Vector center) {
                        return std::hypot(next.x - center.x, next.y - center.y) <= radius;
                    });
                if (inside)
                {
                    clearance = ClosestGnb(position, next, gnbPositions);
                }
            }
            NS_ABORT_MSG_IF(clearance < config.minDistance, "Could not extend a valid UE route");
            const double nextTime = length == step * speed && step == config.duration - elapsed
                                        ? config.duration
                                        : elapsed + length / speed;
            NS_ABORT_MSG_IF(Seconds(nextTime) <= Seconds(elapsed),
                            "UE route step below time resolution");
            mobility->AddWaypoint(Waypoint(Seconds(nextTime), next));
            topology.closestRouteDistance = std::min(topology.closestRouteDistance, clearance);
            position = next;
            elapsed = nextTime;
        }
    }
    return topology;
}

} // namespace hdt
