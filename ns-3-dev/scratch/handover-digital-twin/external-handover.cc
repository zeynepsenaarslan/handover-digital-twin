/*
 * SPDX-License-Identifier: GPL-2.0-only
 */

#include "external-handover.h"

#include "ns3/abort.h"
#include "ns3/nr-gnb-net-device.h"
#include "ns3/nr-gnb-rrc.h"
#include "ns3/nr-ue-net-device.h"
#include "ns3/nr-ue-rrc.h"
#include "ns3/simulator.h"

#include <charconv>
#include <chrono>
#include <cstring>
#include <sstream>
#include <set>
#include <vector>
#include <poll.h>
#include <sys/socket.h>
#include <sys/un.h>
#include <unistd.h>
#include <fstream>
#include <map>
#include <memory>
#include <string_view>

using namespace ns3;

namespace hdt
{
namespace
{

/** One command as represented in the input file and lifecycle log. */
struct Decision
{
    uint64_t id;       ///< One-based CSV data row
    uint64_t time;     ///< Desired simulation time in ns
    uint64_t imsi;     ///< Stable UE identity
    uint16_t target;   ///< Requested cell ID
};

/** Lifecycle of an accepted command. */
struct Attempt
{
    Decision decision;  ///< Original command
    uint16_t source;    ///< Serving cell when submitted
    int64_t applied;    ///< Submission time in ns
    int64_t start{-1};  ///< UE RRC handover start time in ns, if observed
    bool failed{false}; ///< At least one gNB failure trace was observed
};

/** Owns the external command event streams and trace callbacks for one simulation. */
struct Controller
{
    Ptr<NrHelper> helper;                             ///< NR handover helper
    std::map<uint64_t, Ptr<NrUeNetDevice>> ues;         ///< UE by IMSI
    std::map<uint16_t, Ptr<NrGnbNetDevice>> cells;      ///< gNB by cell ID
    std::map<uint64_t, Attempt> pending;               ///< Active command per IMSI
    std::ofstream events;                             ///< Lifecycle output

    /**
     * Record an external command lifecycle event and the live UE RRC state.
     * @param attempt Command and correlation state
     * @param event Lifecycle stage
     * @param detail Reason or trace source
     * @param traceCell Cell from the trace payload, or zero when absent
     */
    void Log(const Attempt& attempt,
             const char* event,
             const char* detail = "",
             uint16_t traceCell = 0)
    {
        const auto [id, time, imsi, target] = attempt.decision;
        const auto now = Simulator::Now().GetNanoSeconds();
        events << id << ',' << time << ',' << now << ',' << imsi << ',' << attempt.source << ','
               << target << ',' << event << ',' << detail << ',';
        if (traceCell)
        {
            events << traceCell;
        }
        events << ',';
        if (auto ue = ues.find(imsi); ue != ues.end())
        {
            const auto rrc = ue->second->GetRrc();
            events << rrc->GetCellId() << ',' << rrc->GetRnti() << ',' << rrc->GetState();
        }
        else
        {
            events << ",,";
        }
        events << ',';
        if (attempt.applied >= 0)
        {
            events << now - attempt.applied;
        }
        events << ',';
        if (attempt.start >= 0)
        {
            events << now - attempt.start;
        }
        events << '\n';
    }

    /**
     * Resolve serving context and submit a validated command.
     * @param decision Command due at the current simulation time
     * @param expectedSource Observed source cell, or zero for open-loop commands
     */
    void Apply(Decision decision, uint16_t expectedSource = 0)
    {
        Attempt attempt{decision, 0, -1};
        const auto ue = ues.find(decision.imsi);
        if (ue == ues.end())
        {
            Log(attempt, "rejected", "unknown_imsi");
            return;
        }
        auto rrc = ue->second->GetRrc();
        attempt.source = rrc->GetCellId();
        if (expectedSource && attempt.source != expectedSource)
        {
            Log(attempt, "rejected", "source_changed_since_observation");
            return;
        }
        if (!cells.contains(decision.target))
        {
            Log(attempt, "rejected", "unknown_target");
            return;
        }
        if (pending.contains(decision.imsi))
        {
            Log(attempt, "rejected", "handover_pending");
            return;
        }
        const auto source = cells.find(attempt.source);
        const auto rnti = rrc->GetRnti();
        if (rrc->GetState() != NrUeRrc::CONNECTED_NORMALLY || rnti == 0 ||
            source == cells.end())
        {
            Log(attempt, "rejected", "ue_not_connected");
            return;
        }
        auto sourceRrc = source->second->GetRrc();
        if (!sourceRrc->HasUeManager(rnti) ||
            sourceRrc->GetUeManager(rnti)->GetImsi() != decision.imsi ||
            sourceRrc->GetUeManager(rnti)->GetState() != NrUeManager::CONNECTED_NORMALLY)
        {
            Log(attempt, "rejected", "source_context_not_ready");
            return;
        }
        if (attempt.source == decision.target)
        {
            Log(attempt, "rejected", "already_serving");
            return;
        }
        attempt.applied = Simulator::Now().GetNanoSeconds();
        pending.emplace(decision.imsi, attempt);
        helper->HandoverRequest(NanoSeconds(0), ue->second, source->second, decision.target);
        Log(attempt, "applied");
    }

    /**
     * Correlate the UE handover start trace.
     * @param imsi UE identity
     * @param cell Source cell
     * @param rnti Source RNTI
     * @param target Target cell
     */
    void Start(uint64_t imsi, uint16_t cell, uint16_t rnti, uint16_t target)
    {
        (void)rnti;
        auto it = pending.find(imsi);
        if (it != pending.end() && it->second.source == cell && it->second.decision.target == target)
        {
            it->second.start = Simulator::Now().GetNanoSeconds();
            Log(it->second, "started", "ue_rrc", cell);
        }
    }

    /**
     * Correlate UE completion or failure.
     * @param success Whether the UE completed handover
     * @param imsi UE identity
     * @param cell Reported cell
     * @param rnti Reported RNTI
     */
    void End(bool success, uint64_t imsi, uint16_t cell, uint16_t rnti)
    {
        (void)rnti;
        auto it = pending.find(imsi);
        if (it != pending.end() && it->second.start >= 0 &&
            it->second.decision.target == cell)
        {
            Log(it->second, success ? "completed" : "failed", "ue_rrc", cell);
            pending.erase(it);
        }
    }

    /**
     * Record gNB failure evidence while retaining the lock until UE outcome or stop.
     * @param reason gNB trace source
     * @param imsi UE identity
     * @param rnti Reported RNTI
     * @param cell Reporting cell
     */
    void GnbFailure(const char* reason, uint64_t imsi, uint16_t rnti, uint16_t cell)
    {
        (void)rnti;
        auto it = pending.find(imsi);
        if (it != pending.end() && (cell == it->second.source || cell == it->second.decision.target))
        {
            it->second.failed = true;
            Log(it->second, "failed", reason, cell);
        }
    }

    /** Close pending commands at simulation stop without inferring radio failure. */
    void Finish()
    {
        for (const auto& [imsi, attempt] : pending)
        {
            Log(attempt, attempt.failed ? "failure_observed_at_stop" : "unresolved_at_stop");
        }
        events.close();
        NS_ABORT_MSG_IF(!events, "Could not write external handover events");
    }
};

/**
 * Parse a strict unsigned decimal CSV field.
 * @tparam T Unsigned integer type
 * @param field Field text
 * @param row One-based data row for diagnostics
 * @return Parsed integer
 */
template <typename T>
T
ParseUnsigned(std::string_view field, uint64_t row)
{
    T value{};
    const auto [end, error] = std::from_chars(field.data(), field.data() + field.size(), value);
    NS_ABORT_MSG_IF(error != std::errc{} || end != field.data() + field.size(),
                    "Invalid integer in external decision row " << row);
    return value;
}

/** Set up the common real NR/X2 controller and its event traces. */
std::shared_ptr<Controller>
ConnectController(const std::filesystem::path& output,
                  Ptr<NrHelper> helper,
                  const NetDeviceContainer& ues,
                  const NetDeviceContainer& gnbs)
{
    auto controller = std::make_shared<Controller>();
    controller->helper = helper;
    controller->events.open(output / "external-handover-events.csv");
    NS_ABORT_MSG_IF(!controller->events, "Could not open external handover logs");
    controller->events << "decision_id,decision_time_ns,event_time_ns,imsi,source_cell,target_cell,"
                          "event,detail,trace_cell,ue_cell,ue_rnti,ue_state,since_applied_ns,"
                          "since_start_ns\n";
    for (auto it = ues.Begin(); it != ues.End(); ++it)
    {
        auto ue = DynamicCast<NrUeNetDevice>(*it);
        controller->ues.emplace(ue->GetImsi(), ue);
        auto rrc = ue->GetRrc();
        const bool start = rrc->TraceConnectWithoutContext(
            "HandoverStart", MakeCallback(&Controller::Start, controller.get()));
        const bool ok = rrc->TraceConnectWithoutContext(
            "HandoverEndOk", MakeCallback(&Controller::End, controller.get(), true));
        const bool error = rrc->TraceConnectWithoutContext(
            "HandoverEndError", MakeCallback(&Controller::End, controller.get(), false));
        NS_ABORT_MSG_IF(!start || !ok || !error, "Could not attach external UE handover traces");
    }
    for (auto it = gnbs.Begin(); it != gnbs.End(); ++it)
    {
        auto cell = DynamicCast<NrGnbNetDevice>(*it);
        controller->cells.emplace(cell->GetCellId(), cell);
        for (const char* reason : {"HandoverFailureNoPreamble",
                                   "HandoverFailureMaxRach",
                                   "HandoverFailureLeaving",
                                   "HandoverFailureJoining"})
        {
            const bool connected = cell->GetRrc()->TraceConnectWithoutContext(
                reason, MakeCallback(&Controller::GnbFailure, controller.get(), reason));
            NS_ABORT_MSG_IF(!connected, "Could not attach " << reason);
        }
    }
    return controller;
}

/** Own a per-observation local stream descriptor. */
struct SocketFd
{
    int value{socket(AF_UNIX, SOCK_STREAM | SOCK_NONBLOCK | SOCK_CLOEXEC, 0)}; ///< Descriptor
    ~SocketFd()
    {
        if (value >= 0)
        {
            close(value);
        }
    }
};

using Clock = std::chrono::steady_clock;

/** Send one bounded request and read one bounded reply before a shared wall deadline. */
std::string
Exchange(const sockaddr_un& address, const std::string& request, uint32_t timeoutMs)
{
    SocketFd fd;
    if (fd.value < 0)
    {
        return {};
    }
    const auto deadline = Clock::now() + std::chrono::milliseconds(timeoutMs);
    const auto ready = [&](short events) {
        auto remaining = std::chrono::ceil<std::chrono::milliseconds>(deadline - Clock::now());
        if (remaining.count() <= 0)
        {
            return false;
        }
        pollfd item{fd.value, events, 0};
        return poll(&item, 1, static_cast<int>(remaining.count())) > 0 &&
               (item.revents & events);
    };
    if (connect(fd.value, reinterpret_cast<const sockaddr*>(&address), sizeof(address)) != 0)
    {
        int error{};
        socklen_t length = sizeof(error);
        if (errno != EINPROGRESS || !ready(POLLOUT) ||
            getsockopt(fd.value, SOL_SOCKET, SO_ERROR, &error, &length) != 0 || error)
        {
            return {};
        }
    }
    for (std::size_t sent = 0; sent < request.size();)
    {
        if (!ready(POLLOUT))
        {
            return {};
        }
        auto count = send(fd.value, request.data() + sent, request.size() - sent, MSG_NOSIGNAL);
        if (count <= 0)
        {
            return {};
        }
        sent += count;
    }
    std::string response;
    while (response.size() < 16384 && ready(POLLIN))
    {
        char buffer[2048];
        auto count = recv(fd.value, buffer, sizeof(buffer), 0);
        if (count <= 0)
        {
            return {};
        }
        response.append(buffer, count);
        if (auto newline = response.find('\n'); newline != std::string::npos)
        {
            return newline + 1 == response.size() ? response : std::string{};
        }
    }
    return {};
}

/** Return monotonic wall time for same-host IPC timing, independent of simulation time. */
int64_t
WallNs()
{
    return std::chrono::duration_cast<std::chrono::nanoseconds>(Clock::now().time_since_epoch())
        .count();
}

} // namespace

std::function<void()>
ScheduleExternalHandovers(const std::filesystem::path& input,
                          const std::filesystem::path& output,
                          Ptr<NrHelper> helper,
                          const NetDeviceContainer& ues,
                          const NetDeviceContainer& gnbs,
                          Time stop)
{
    std::ifstream file(input);
    std::string line;
    const auto readLine = [&]() {
        if (!std::getline(file, line))
        {
            return false;
        }
        if (!line.empty() && line.back() == '\r')
        {
            line.pop_back();
        }
        return true;
    };
    NS_ABORT_MSG_IF(!readLine() || line != "time_ns,imsi,target_cell",
                    "Expected external decision CSV header time_ns,imsi,target_cell");
    auto controller = ConnectController(output, helper, ues, gnbs);
    std::ofstream decisions(output / "external-handover-decisions.csv");
    NS_ABORT_MSG_IF(!decisions, "Could not open external decisions");
    decisions << "decision_id,time_ns,imsi,target_cell\n";
    for (uint64_t id = 1; readLine(); ++id)
    {
        const std::string_view row(line);
        const auto first = row.find(',');
        const auto second = row.find(',', first == row.npos ? first : first + 1);
        NS_ABORT_MSG_IF(second == row.npos, "Invalid external decision row " << id);
        const Decision decision{id,
                                ParseUnsigned<uint64_t>(row.substr(0, first), id),
                                ParseUnsigned<uint64_t>(row.substr(first + 1, second - first - 1), id),
                                ParseUnsigned<uint16_t>(row.substr(second + 1), id)};
        NS_ABORT_MSG_IF(decision.time >= static_cast<uint64_t>(stop.GetNanoSeconds()),
                        "External decision outside simulation in row " << id);
        decisions << id << ',' << decision.time << ',' << decision.imsi << ',' << decision.target
                  << '\n';
        Simulator::Schedule(NanoSeconds(decision.time), [controller, decision]() {
            controller->Apply(decision);
        });
    }
    decisions.close();
    NS_ABORT_MSG_IF(file.bad() || !decisions, "Could not copy external handover decisions");
    return [controller]() { controller->Finish(); };
}

LiveHandover
MakeLiveHandover(const std::filesystem::path& socketPath,
                 const std::filesystem::path& output,
                 Ptr<NrHelper> helper,
                 const NetDeviceContainer& ues,
                 const NetDeviceContainer& gnbs,
                 Time stop,
                 Time delay,
                 uint32_t timeoutMs)
{
    auto controller = ConnectController(output, helper, ues, gnbs);
    sockaddr_un address{};
    address.sun_family = AF_UNIX;
    const std::string path = socketPath.string();
    NS_ABORT_MSG_IF(path.size() >= sizeof(address.sun_path), "Unix socket path too long");
    std::memcpy(address.sun_path, path.c_str(), path.size() + 1);

    auto observations = std::make_shared<std::ofstream>(output / "twin-ipc.csv");
    auto commands = std::make_shared<std::ofstream>(output / "twin-commands.csv");
    NS_ABORT_MSG_IF(!*observations || !*commands, "Cannot open live control logs");
    *observations << "observation_id,time_ns,send_wall_ns,response_wall_ns,status,commands\n";
    *commands << "decision_id,observation_id,time_ns,apply_time_ns,imsi,source_cell,target_cell\n";

    auto observe = [controller, observations, commands, address, stop, delay, timeoutMs,
                    sequence = uint64_t{0}, commandId = uint64_t{0}](uint64_t gridEnd, uint64_t slotEnd) mutable {
        const auto now = Simulator::Now();
        const auto stamp = now.GetNanoSeconds();
        std::ostringstream request;
        request << 1 << ' ' << ++sequence << ' ' << stamp << ' ';
        const auto sent = WallNs();
        request << sent << ' ' << gridEnd << ' ' << slotEnd;
        for (const auto& [imsi, ue] : controller->ues)
        {
            const auto rrc = ue->GetRrc();
            request << ' ' << imsi << ' ' << rrc->GetCellId() << ' '
                    << (rrc->GetState() == NrUeRrc::CONNECTED_NORMALLY) << ' '
                    << controller->pending.contains(imsi);
        }
        request << '\n';
        auto response = Exchange(address, request.str(), timeoutMs);
        const auto arrived = WallNs();
        std::istringstream reply(response);
        uint64_t version{}, id{};
        int64_t responseTime{};
        unsigned count{};
        bool valid = bool(reply >> version >> id >> responseTime >> count) && version == 1 &&
                     id == sequence && responseTime == stamp && count <= controller->ues.size();
        std::vector<std::tuple<uint64_t, uint16_t, uint16_t>> requested;
        std::set<uint64_t> seen;
        for (unsigned i = 0; valid && i < count; ++i)
        {
            uint64_t imsi{};
            unsigned source{}, target{};
            valid = bool(reply >> imsi >> source >> target) && controller->ues.contains(imsi) &&
                    source > 0 && source <= UINT16_MAX && target > 0 && target <= UINT16_MAX &&
                    seen.insert(imsi).second;
            if (valid)
            {
                requested.emplace_back(imsi, source, target);
            }
        }
        std::string trailing;
        valid = valid && !(reply >> trailing);
        const bool applies = valid && now + delay < stop;
        *observations << sequence << ',' << stamp << ',' << sent << ',' << arrived << ','
                      << (response.empty() ? "unavailable" : !valid ? "invalid_reply" :
                          !applies && count ? "beyond_stop" : "ok")
                      << ',' << (applies ? count : 0) << '\n';
        if (applies)
        {
            for (const auto& [imsi, source, target] : requested)
            {
                Decision decision{++commandId, static_cast<uint64_t>(stamp), imsi, target};
                *commands << commandId << ',' << sequence << ',' << stamp << ','
                          << (now + delay).GetNanoSeconds() << ',' << imsi << ',' << source << ','
                          << target << '\n';
                Simulator::Schedule(delay, [controller, decision, source]() {
                    controller->Apply(decision, source);
                });
            }
        }
    };
    return {std::move(observe), [controller, observations, commands]() {
                controller->Finish();
                observations->close();
                commands->close();
                NS_ABORT_MSG_IF(!*observations || !*commands, "Could not write live control logs");
            }};
}

} // namespace hdt
