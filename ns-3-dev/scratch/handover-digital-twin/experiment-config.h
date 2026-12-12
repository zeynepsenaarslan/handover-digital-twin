/*
 * SPDX-License-Identifier: GPL-2.0-only
 */

#ifndef HANDOVER_DIGITAL_TWIN_EXPERIMENT_CONFIG_H
#define HANDOVER_DIGITAL_TWIN_EXPERIMENT_CONFIG_H

#include "ns3/command-line.h"

#include <cstdint>
#include <string>

namespace hdt
{

/** Parameters for a single UMi validation run. */
struct ExperimentConfig
{
    uint32_t sites{7};                   ///< Number of sites on the hexagonal lattice
    uint32_t sectors{1};                 ///< Number of gNB sectors per site
    uint32_t ues{50};                    ///< Number of mobile UEs
    double isd{200};                     ///< Intersite distance in meters
    double gnbHeight{10};                ///< Antenna height in meters
    double ueHeight{1.5};                ///< UE height in meters
    double minDistance{10};              ///< Minimum horizontal distance to any gNB in meters
    double minSpeed{1};                  ///< Minimum UE speed in m/s
    double maxSpeed{20};                 ///< Maximum UE speed in m/s
    double evaluationStart{0};          ///< Warm-up boundary for offline analysis, in seconds
    double stationarySeconds{0};         ///< Initial stationary interval
    std::string association{"closest"};  ///< Initial selection mode
    bool associationAudit{false};         ///< Run controlled score checks
    double duration{10};                 ///< Simulation duration in seconds
    double frequency{3.5e9};             ///< BWP center frequency in Hz
    double bandwidth{20e6};              ///< BWP bandwidth in Hz
    uint32_t numerology{1};              ///< NR numerology
    double firstGnbPowerOffsetDb{0};    ///< Power offset for the first gNB in controlled runs
    double gnbPower{30};                 ///< gNB PHY transmit power in dBm
    double uePower{23};                  ///< UE PHY transmit power in dBm
    uint32_t gnbRows{1};                 ///< gNB array rows
    uint32_t gnbColumns{1};              ///< gNB array columns
    uint32_t ueRows{1};                  ///< UE array rows
    uint32_t ueColumns{1};               ///< UE array columns
    double downtilt{0};                  ///< gNB antenna downtilt in degrees
    bool directional{false};             ///< Use 3GPP gNB elements with one sector per site
    bool srs{true};                           ///< Schedule SRS in UL and flexible slots
    std::string tddPattern;              ///< Optional explicit gNB slot pattern
    bool shadowing{true};                ///< Enable correlated shadow fading
    std::string condition{"Default"};    ///< Channel condition mode
    std::string buildingsFile;           ///< CSV of building bounds in meters
    uint32_t attenuationUe{0};           ///< Zero-based UE index for an independent impairment
    uint32_t attenuationGnb{0};          ///< Zero-based gNB index for an independent impairment
    double attenuationDb{0};             ///< Additional reciprocal link attenuation
    double attenuationStart{0};          ///< Attenuation start in seconds
    double attenuationEnd{0};            ///< Attenuation end in seconds
    uint32_t conditionMs{0};             ///< LOS/NLOS redraw threshold in ms
    uint32_t channelMs{20};              ///< Procedure A update threshold in ms
    uint32_t measurementMs{200};         ///< PHY measurement averaging window in ms
    uint32_t gridMs{20};                 ///< Output time step in ms
    uint32_t seed{1};                    ///< RNG seed
    uint64_t run{1};                     ///< RNG run number
    double hysteresis{3};                ///< A3 hysteresis in dB
    uint32_t tttMs{256};                 ///< A3 time to trigger in ms
    uint32_t pingPongMs{1000};               ///< Maximum time between reverse handover completions
    std::string twinSocket;              ///< Local live control socket
    uint32_t twinTimeoutMs{250};         ///< Wall time budget per control barrier
    uint32_t twinDelayMs{0};             ///< Experimental simulated control delay
    std::string handoverDecisions;       ///< External command CSV, requiring A3 disabled
    bool handover{true};                 ///< Enable measurement-triggered A3 handover
    std::string traffic{"dl"};           ///< Traffic direction: dl, ul, both, or none
    uint32_t packetSize{256};            ///< UDP datagram size in bytes
    std::string trafficDemandFile;      ///< Optional UE-index inter-packet interval overrides
    double packetIntervalMs{20};         ///< UDP interval per flow in ms
    double trafficStart{0.3};            ///< Earliest traffic start in seconds
    std::string output{"hdt-output"};    ///< Destination for run outputs

    /**
     * Parse and validate the experiment configuration.
     * @param argc Argument count
     * @param argv Command line arguments
     */
    void Parse(int argc, char** argv);

    /**
     * Serialize the effective configuration as reproducible command-line arguments.
     * @return One argument per line
     */
    std::string Arguments() const;
};

} // namespace hdt

#endif
