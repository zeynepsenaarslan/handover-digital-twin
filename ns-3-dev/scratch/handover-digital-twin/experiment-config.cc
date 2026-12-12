/*
 * SPDX-License-Identifier: GPL-2.0-only
 */

#include "experiment-config.h"

#include "ns3/abort.h"
#include "ns3/nstime.h"

#include <algorithm>
#include <array>
#include <cmath>
#include <iomanip>
#include <limits>
#include <sstream>
#include <type_traits>

namespace hdt
{

namespace
{

/**
 * Visit the experiment options for both argument parsing and provenance output.
 * @tparam Config Configuration type with const qualification matching the caller
 * @tparam Visitor Callable accepting the name, help and value of each option
 * @param c Configuration to visit
 * @param visit Callable used for each option
 */
template <typename Config, typename Visitor>
void
VisitOptions(Config& c, Visitor visit)
{
    visit("sites", "Number of sites on the hexagonal lattice", c.sites);
    visit("sectors", "Sectors per site (1 or 3)", c.sectors);
    visit("ues", "Mobile UE count", c.ues);
    visit("isd", "Intersite distance in meters", c.isd);
    visit("gnbHeight", "gNB height in meters", c.gnbHeight);
    visit("ueHeight", "UE height in meters", c.ueHeight);
    visit("minDistance", "Minimum horizontal gNB-UE distance in meters", c.minDistance);
    visit("minSpeed", "Minimum speed in m/s", c.minSpeed);
    visit("maxSpeed", "Maximum speed in m/s", c.maxSpeed);
    visit("evaluationStart", "Start of evaluation in seconds; logging remains continuous",
          c.evaluationStart);
    visit("stationarySeconds", "Initial stationary period in seconds", c.stationarySeconds);
    visit("association", "Initial selection: closest, score, matched-closest, or native-audit", c.association);
    visit("associationAudit", "Audit native and independent scores before initial attach",
          c.associationAudit);
    visit("duration", "Simulation duration in seconds", c.duration);
    visit("frequency", "BWP center frequency in Hz", c.frequency);
    visit("bandwidth", "BWP bandwidth in Hz", c.bandwidth);
    visit("numerology", "NR numerology", c.numerology);
    visit("firstGnbPowerOffsetDb", "Offset to first gNB transmit power in dB", c.firstGnbPowerOffsetDb);
    visit("gnbPower", "gNB PHY power in dBm", c.gnbPower);
    visit("uePower", "UE PHY power in dBm", c.uePower);
    visit("gnbRows", "gNB antenna array rows", c.gnbRows);
    visit("gnbColumns", "gNB antenna array columns", c.gnbColumns);
    visit("ueRows", "UE antenna array rows", c.ueRows);
    visit("ueColumns", "UE antenna array columns", c.ueColumns);
    visit("downtilt", "gNB antenna downtilt in degrees", c.downtilt);
    visit("directional", "Use 3GPP gNB antenna elements for one-sector sites", c.directional);
    visit("srs", "Enable scheduler SRS in UL and flexible slots", c.srs);
    visit("tddPattern", "Explicit gNB slot pattern (e.g. DL|DL|DL|DL|UL|)", c.tddPattern);
    visit("shadowing", "Enable correlated shadow fading", c.shadowing);
    visit("condition", "UMi channel condition: Default, LOS, NLOS or Buildings", c.condition);
    visit("buildingsFile", "CSV building boxes in meters", c.buildingsFile);
    visit("attenuationUe", "Zero-based UE index for independent attenuation", c.attenuationUe);
    visit("attenuationGnb", "Zero-based gNB index for independent attenuation", c.attenuationGnb);
    visit("attenuationDb", "Additional reciprocal link loss in dB", c.attenuationDb);
    visit("attenuationStart", "Additional link loss start in seconds", c.attenuationStart);
    visit("attenuationEnd", "Additional link loss end in seconds", c.attenuationEnd);
    visit("conditionMs", "LOS/NLOS redraw threshold in ms; zero caches the initial draw",
          c.conditionMs);
    visit("channelMs", "Procedure A update threshold in ms; zero disables updates", c.channelMs);
    visit("measurementMs", "PHY measurement window in ms", c.measurementMs);
    visit("gridMs", "Regular view interval in ms", c.gridMs);
    visit("seed", "Random seed", c.seed);
    visit("run", "Random run number", c.run);
    visit("hysteresis", "A3 hysteresis in dB", c.hysteresis);
    visit("tttMs", "A3 time to trigger in ms", c.tttMs);
    visit("pingPongMs", "Reverse handover completion threshold in ms; zero disables detection",
          c.pingPongMs);
    visit("twinSocket", "Unix socket for live control", c.twinSocket);
    visit("twinTimeoutMs", "Wall timeout per control barrier in ms", c.twinTimeoutMs);
    visit("twinDelayMs", "Experimental simulated control delay in ms", c.twinDelayMs);
    visit("handoverDecisions", "External CSV: time_ns,imsi,target_cell", c.handoverDecisions);
    visit("handover", "Enable A3 handover", c.handover);
    visit("traffic", "UDP traffic direction: dl, ul, both or none", c.traffic);
    visit("packetSize", "UDP packet bytes", c.packetSize);
    visit("trafficDemandFile", "CSV overrides: ue_index,interval_ms", c.trafficDemandFile);
    visit("packetIntervalMs", "UDP inter-packet interval per UE and direction", c.packetIntervalMs);
    visit("trafficStart", "Earliest traffic start in seconds", c.trafficStart);
    visit("output", "New or empty output directory", c.output);
}

} // namespace

void
ExperimentConfig::Parse(int argc, char** argv)
{
    ns3::CommandLine cmd(__FILE__);
    VisitOptions(*this, [&cmd](const char* name, const char* help, auto& value) {
        cmd.AddValue(name, help, value);
    });
    cmd.Parse(argc, argv);

    VisitOptions(*this, [](const char* name, const char*, const auto& value) {
        if constexpr (std::is_same_v<std::decay_t<decltype(value)>, double>)
        {
            NS_ABORT_MSG_IF(!std::isfinite(value), name << " must be finite");
        }
    });

    NS_ABORT_MSG_IF(sites == 0 || ues == 0 || (sectors != 1 && sectors != 3) ||
                        uint64_t(sites) * sectors + ues >= std::numeric_limits<uint16_t>::max(),
                    "Invalid number of sites, sectors or UEs");
    NS_ABORT_MSG_IF(minDistance < 10 || isd / 2 <= minDistance || gnbHeight <= 0 ||
                        ueHeight <= 0 || gnbHeight == ueHeight,
                    "Invalid UMi geometry");
    NS_ABORT_MSG_IF(evaluationStart < 0 ||
                        ns3::Seconds(evaluationStart) >= ns3::Seconds(duration),
                    "Evaluation must start inside the simulation");
    NS_ABORT_MSG_IF(stationarySeconds < 0 || stationarySeconds >= duration,
                    "Initial stationary period must be shorter than the run");
    NS_ABORT_MSG_IF(association != "closest" && association != "score" &&
                        association != "matched-closest" && association != "native-audit",
                    "Unknown initial association mode");
    NS_ABORT_MSG_IF((associationAudit || association == "native-audit") && sites * sectors < 2,
                    "Initial association audit requires at least two cells");
    NS_ABORT_MSG_IF(association == "native-audit" && !associationAudit,
                    "Native attachment is available only during an association audit");
    NS_ABORT_MSG_IF(minSpeed <= 0 || maxSpeed < minSpeed || duration <= 0 ||
                        minSpeed * duration < 1e-6,
                    "Invalid speed or simulation duration");
    NS_ABORT_MSG_IF(frequency <= 0 || bandwidth <= 0 || numerology > 4 ||
                        gnbRows == 0 || gnbColumns == 0 || ueRows == 0 || ueColumns == 0,
                    "Invalid BWP or array configuration");
    NS_ABORT_MSG_IF(condition != "Default" && condition != "LOS" && condition != "NLOS" &&
                        condition != "Buildings",
                    "Unknown channel condition");
    NS_ABORT_MSG_IF((condition == "Buildings") != !buildingsFile.empty(),
                    "Buildings mode requires a building file");
    NS_ABORT_MSG_IF(attenuationDb < 0 ||
                        (attenuationDb > 0 &&
                         (condition == "Buildings" || attenuationUe >= ues ||
                          attenuationGnb >= sites * sectors || attenuationStart < 0 ||
                          ns3::Seconds(attenuationEnd) <= ns3::Seconds(attenuationStart) ||
                          attenuationEnd > duration)),
                    "Invalid attenuation interval or target; use a separate run from Buildings");
    NS_ABORT_MSG_IF(condition != "Default" && conditionMs != 0,
                    "A fixed condition has no redraw threshold");
    NS_ABORT_MSG_IF(measurementMs == 0 || gridMs == 0 || output.empty() || seed == 0,
                    "Invalid measurement interval, output directory or seed");
    constexpr std::array supportedTtt{0u,   40u,  64u,  80u,  100u,  128u,  160u,  256u,
                                      320u, 480u, 512u, 640u, 1024u, 1280u, 2560u, 5120u};
    NS_ABORT_MSG_IF(!twinSocket.empty() && (handover || !handoverDecisions.empty() ||
                                          !twinTimeoutMs || twinTimeoutMs > 10000 ||
                                          gridMs != 20 || measurementMs != 20),
                    "Live control requires NoOp, no command file and 20 ms grid/measurements");
    NS_ABORT_MSG_IF(handover && !handoverDecisions.empty(), "External commands require --handover=0");
    NS_ABORT_MSG_IF(hysteresis < 0 || hysteresis > 15 ||
                        std::find(supportedTtt.begin(), supportedTtt.end(), tttMs) ==
                            supportedTtt.end(),
                    "Use 0..15 dB hysteresis and a supported RRC TTT");
    NS_ABORT_MSG_IF(traffic != "dl" && traffic != "ul" && traffic != "both" && traffic != "none",
                    "Unknown traffic direction");
    NS_ABORT_MSG_IF(traffic == "none" && !trafficDemandFile.empty(),
                    "A traffic demand file requires active traffic");
    NS_ABORT_MSG_IF(traffic != "none" &&
                        (packetSize < 12 || packetSize > 1400 ||
                         ns3::Seconds(packetIntervalMs / 1000) <= ns3::Seconds(0) ||
                         trafficStart < 0 || trafficStart >= duration),
                    "Invalid UDP traffic configuration");
}

std::string
ExperimentConfig::Arguments() const
{
    std::ostringstream out;
    out << std::setprecision(17);
    VisitOptions(*this, [&out](const char* name, const char*, const auto& value) {
        out << "--" << name << '=' << value << '\n';
    });
    return out.str();
}

} // namespace hdt
