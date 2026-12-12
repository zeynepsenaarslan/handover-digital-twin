# Denklem–kaynak kod eşlemesi

Satırlar bu yerel yayın kopyasına aittir. GitHub bağıl dosya bağlantıları commit görünümünde satır çapasına gider. Eşik, ayar ve deney bağlamı için [kanıt matrisi](ns-3-dev/scratch/handover-digital-twin/EVIDENCE_MATRIX.md) ve [sunum analizi](ns-3-dev/scratch/handover-digital-twin/research/PRESENTATION_PILOT_ANALYSIS.md).

## 1 · RSRP farkı

**Doğrudan uygulanmış.** ΔR(t)=RSRP_c(t)−RSRP_s(t). c aday, s serving, t karar anı.

`candidate_features`. c ve s ham dBm; delta_rsrp dB. Eğitim ve 30 s canlı. [Kaynak 65–79](ns-3-dev/scratch/handover-digital-twin/dataset/build.py#L65-L79)

```python
def candidate_features(t, imsi, bwp, serving, candidate, row, fresh, history, utilization):
    """Shared offline/live feature assembly. Inputs are observations only."""
    skey = imsi, bwp, serving
    ckey = imsi, bwp, candidate
    s, s_age = fresh[skey]
    c, c_age = fresh[ckey]
    vx, vy = float(row["vx_mps"]), float(row["vy_mps"])
    norm = math.hypot(vx, vy)
    features = dict(time_ns=t, imsi=imsi,
                    bwp=bwp, serving_cell=serving, candidate_cell=candidate,
                    speed_mps=float(row["speed_mps"]), heading_cos=vx/norm if norm else 0,
                    heading_sin=vy/norm if norm else 0, serving_rsrp=s, candidate_rsrp=c,
                    delta_rsrp=c-s, serving_age_ms=s_age, candidate_age_ms=c_age,
                    serving_prb=utilization.get(serving),
                    candidate_prb=utilization.get(candidate))
```

## 2 · Karar ve uygulama

**Doğrudan uygulanmış.** tₑ=t_d+τ. t_d karar, τ deneysel simülasyon gecikmesi, tₑ uygulama.

`MakeLiveHandover`. stamp/now karar, delay gecikme. 30 s kollarında τ=0; kontrollü kolda 5 ms. Duvar saati ve UE tamamlanması ayrı. [Kaynak 493–508](ns-3-dev/scratch/handover-digital-twin/external-handover.cc#L493-L508)

```cpp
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
```

## 3 · Giriş koşulu

**Doğrudan uygulanmış.** ΔR_f(t_d)>H, yalnız A3. H=3 dB, f filtreli ölçüm.

`Policy.evaluate`. margin filtreli dB, hysteresis H, ready TTT koşulu. RF/PRB modunda karşılaştırılan nicelik skordur. [Kaynak 68–86](ns-3-dev/scratch/handover-digital-twin/decision_engine/policy.py#L68-L86)

```python
        candidates = []
        for cell, (power, age) in fresh.items():
            with_load = bool(cfg.load_weight and serving in loads and cell in loads)
            if cell == serving or (cfg.load_weight and not with_load and not load_fallback):
                continue
            margin = power - base
            score = margin + (cfg.load_weight * (loads[serving] - loads[cell]) if with_load else 0)
            score += (bonus or {}).get(cell, 0)
            eligible = score > cfg.hysteresis and (not with_load or margin >= cfg.min_radio_margin)
            candidates.append((eligible, score, -cell, margin, power, age))

        eligible_cells = {-item[2] for item in candidates if item[0]}
        self.eligible_since = {cell: self.eligible_since.get(cell, time) for cell in eligible_cells}
        if not candidates:
            return {"reason": "no_fresh_candidate_with_required_inputs"}
        ready = [item for item in candidates if item[0] and
                 time - self.eligible_since[-item[2]] >= cfg.ttt_ns]
        eligible, score, neg_cell, margin, power, age = max(ready or candidates)
        cell = -neg_cell
```

## 4 · Uygulamada avantajın kaybı

**Teorik problem tanımı.** ΔR(tₑ)≤H. tₑ uygulama, H eşik.

`MakeLiveHandover`. Kod uygulamayı zamanlar. Uygulamada yeni RSRP ile bu eşitsizliği ölçüp kararı iptal eden kapı yok. Arşivde 2.877 komut t_d=tₑ. [Kaynak 498–508](ns-3-dev/scratch/handover-digital-twin/external-handover.cc#L498-L508)

```cpp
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
```

## 5 · En güçlü hücre

**Dolaylı olarak uygulanmış.** c*=argmax_c RSRP_c(t). c aday kimliği.

`Policy.evaluate`. A3 için hazır adaylar içinde margin sıralaması eşdeğer; TTT ve bağlama bağlı. Genel politikada score kullanılır. Başlangıç closest varsayılan; score modu bağımsız başlangıç skorunu büyütür. [Kaynak 75–88](ns-3-dev/scratch/handover-digital-twin/decision_engine/policy.py#L75-L88)

```python
            score += (bonus or {}).get(cell, 0)
            eligible = score > cfg.hysteresis and (not with_load or margin >= cfg.min_radio_margin)
            candidates.append((eligible, score, -cell, margin, power, age))

        eligible_cells = {-item[2] for item in candidates if item[0]}
        self.eligible_since = {cell: self.eligible_since.get(cell, time) for cell in eligible_cells}
        if not candidates:
            return {"reason": "no_fresh_candidate_with_required_inputs"}
        ready = [item for item in candidates if item[0] and
                 time - self.eligible_since[-item[2]] >= cfg.ttt_ns]
        eligible, score, neg_cell, margin, power, age = max(ready or candidates)
        cell = -neg_cell
        elapsed = time - self.eligible_since[cell] if eligible else None
        reason = ("epoch_already_emitted" if self.emitted else "trigger" if ready else
```

## 5b · Başlangıç skoru

**Doğrudan uygulanmış.** c*=argmax q_c veya argmin d_c. q başlangıç skoru, d mesafe.

`AttachInitial`. score, bestScore, distance, bestDistance. Native audit ve 7/21 hücre eşlenmiş çalışmalar. [Kaynak 134–149](ns-3-dev/scratch/handover-digital-twin/initial-selection.cc#L134-L149)

```cpp
                if (distance < bestDistance)
                {
                    bestDistance = distance;
                    closest = i;
                }
                if (score > bestScore)
                {
                    bestScore = score;
                    strongest = i;
                }
                distances.push_back(distance);
                corrected.push_back(score);
            }
            NS_ABORT_MSG_IF(config.association == "score" && !std::isfinite(bestScore),
                            "No finite initial association score");
            const auto selected = config.association == "score" ? strongest : closest;
```

## 6 · Hücre yükü

**Doğrudan uygulanmış.** L_c=ΣU_c/ΣA_c. U kullanılan, A kullanılabilir PRB-sembol.

`Twin.update`. used_prb_symbols/available_prb_symbols. Son 100 ms; slot bitişi karar anından önce. 30 s PRB ve RF+PRB. [Kaynak 65–74](ns-3-dev/scratch/handover-digital-twin/twin/state.py#L65-L74)

```python
        while self.slots and int(self.slots[0]["time_ns"]) < t - 100 * MS:
            self.slots.popleft()
        totals = defaultdict(lambda: [0, 0])
        for row in self.slots:
            if int(row["time_ns"]) + self.slot_ns < t:
                values = totals[int(row["bwp"]), int(row["cell"])]
                values[0] += int(row["used_prb_symbols"])
                values[1] += int(row["available_prb_symbols"])
        usage = {key: used / capacity for key, (used, capacity) in totals.items() if capacity}

```

## 7 · Oran aralığı

**Dolaylı olarak uygulanmış.** 0≤L_c≤1. 0≤U_c≤A_c ve A_c>0 önkoşuluyla.

`QualityMetrics::OnSlot`. used ve capacity; capacity=rb×symbols; payda sıfırsa boş. Oran kırpılmıyor. Slot ve canlı PRB denetimleri. [Kaynak 125–133](ns-3-dev/scratch/handover-digital-twin/quality-metrics.cc#L125-L133)

```cpp
    const uint64_t capacity = uint64_t(rb) * symbols;
    m_slots << Simulator::Now().GetNanoSeconds() << ',' << slot.Normalize() << ',' << cell << ','
            << bwp << ',' << scheduled << ',' << used << ',' << usedSymbols << ',' << rb << ','
            << symbols << ',' << capacity << ',';
    if (capacity > 0)
    {
        m_slots << double(used) / capacity;
    }
    m_slots << '\n';
```

## 8 · RSRP süzgeci

**Doğrudan uygulanmış.** F_k=F_{k−1}+α(M_k−F_{k−1}), α=0,5 (canlı). F filtreli, M ham.

`Policy.observe`. old, raw, cfg.alpha; kaynak zamanındaki boşlukta yeniden başlangıç. Replay ve canlı. [Kaynak 41–51](ns-3-dev/scratch/handover-digital-twin/decision_engine/policy.py#L41-L51)

```python

        for cell, raw in samples.items():
            if not isfinite(raw):
                continue
            sample_time = sample_times[cell] if sample_times is not None else time
            old, observed = self.filtered.get(cell, (raw, sample_time))
            if sample_time - observed > cfg.max_age_ns:
                old = raw
            self.filtered[cell] = (old + cfg.alpha * (raw - old), sample_time)

        return self.evaluate(time, loads, bonus, load_fallback=load_fallback)
```

## 9 · Histerezis ve TTT

**Doğrudan uygulanmış.** Q>H ve t−t_ilk≥TTT. Q aday skoru, H histerezis, t_ilk kesintisiz uygunluk başlangıcı.

`Policy.evaluate`. eligible, eligible_since, ttt_ns. Canlı 256 ms nominal; 20 ms bariyerde 260 ms örneği. [Kaynak 73–86](ns-3-dev/scratch/handover-digital-twin/decision_engine/policy.py#L73-L86)

```python
            margin = power - base
            score = margin + (cfg.load_weight * (loads[serving] - loads[cell]) if with_load else 0)
            score += (bonus or {}).get(cell, 0)
            eligible = score > cfg.hysteresis and (not with_load or margin >= cfg.min_radio_margin)
            candidates.append((eligible, score, -cell, margin, power, age))

        eligible_cells = {-item[2] for item in candidates if item[0]}
        self.eligible_since = {cell: self.eligible_since.get(cell, time) for cell in eligible_cells}
        if not candidates:
            return {"reason": "no_fresh_candidate_with_required_inputs"}
        ready = [item for item in candidates if item[0] and
                 time - self.eligible_since[-item[2]] >= cfg.ttt_ns]
        eligible, score, neg_cell, margin, power, age = max(ready or candidates)
        cell = -neg_cell
```

## 10 · PRB ağırlıklı skor

**Doğrudan uygulanmış.** Q=ΔR_f+10(L_s−L_c)+b. b RF katkısı.

`Policy.evaluate`. margin, cfg.load_weight, loads ve bonus. Filtreli marj tabanı −3 dB yalnız iki yük varken; katsayı pilot tercihi. [Kaynak 68–77](ns-3-dev/scratch/handover-digital-twin/decision_engine/policy.py#L68-L77)

```python
        candidates = []
        for cell, (power, age) in fresh.items():
            with_load = bool(cfg.load_weight and serving in loads and cell in loads)
            if cell == serving or (cfg.load_weight and not with_load and not load_fallback):
                continue
            margin = power - base
            score = margin + (cfg.load_weight * (loads[serving] - loads[cell]) if with_load else 0)
            score += (bonus or {}).get(cell, 0)
            eligible = score > cfg.hysteresis and (not with_load or margin >= cfg.min_radio_margin)
            candidates.append((eligible, score, -cell, margin, power, age))
```

## 11 · RF regresyonu

**Dolaylı olarak uygulanmış.** ŷ(x)=(1/B)Σ_b f_b(x). f_b ağaç regresörü, B ağaç sayısı.

`train`. RandomForestRegressor, trees varsayılan 48, model.fit. Ağaç ortalaması kütüphane içinde; kısa bağımsız bölmeler ve holdout. [Kaynak 164–173](ns-3-dev/scratch/handover-digital-twin/dataset/train.py#L164-L173)

```python
                model = make_pipeline(SimpleImputer(strategy="median", keep_empty_features=True),
                                      RandomForestRegressor(n_estimators=trees, max_depth=14,
                                                            min_samples_leaf=5, n_jobs=1,
                                                            random_state=42))
                start = time.perf_counter()
                model.fit(x["train"][observed], y["train"][observed])
                fit_seconds = time.perf_counter() - start
                predict = model.predict
                tag = "basic" if name == "RF temel" else "extended"
                with (output / f"rf-{tag}-{horizon}ms.pkl").open("xb") as stream:
```

## 12 · Tahmin etiketi

**Doğrudan uygulanmış.** y_h=P_c(t+h)−P_s(t+h), h∈{100,200,500} ms.

`generate`. target_time, ckey, skey, future. Sabit çift, tam zaman, eksik/sansür ayrı. [Kaynak 165–174](ns-3-dev/scratch/handover-digital-twin/dataset/build.py#L165-L174)

```python
                        report[f"missing_feature_{key}"] += 1
                for horizon in HORIZONS:
                    target_time = t + horizon * MS
                    target = phy.frames.get(target_time, {}) if target_time < stop else {}
                    future = delta(number(target.get(ckey, ("",))[0]),
                                   number(target.get(skey, ("",))[0]))
                    features[f"target_{horizon}"] = future
                    status = ("censored" if target_time >= stop else
                              "missing" if future is None else "exact")
                    report[f"target_{horizon}_{status}"] += 1
```

## 13 · Karar bonusu

**Doğrudan uygulanmış.** b=clip[0,2](docs/ARSIV.md) (yerel arşiv: `0,25(ŷ₂₀₀−ΔR`)); ΔR≥1 ve ŷ₂₀₀≥H+6,5.

`Twin.decide`. prediction, margin, bonus. Güncel aday ≥−120 dBm ve taze/bağlı durum da gerekli. RF ve RF+PRB. [Kaynak 166–183](ns-3-dev/scratch/handover-digital-twin/twin/state.py#L166-L183)

```python
            bonus = {}
            for cell, prediction in ue.predictions.items():
                if cell in valid:
                    margin = valid[cell][0] - base
                    # Require positive current margin and a forecast above a conservative margin.
                    if margin >= 1 and prediction >= self.settings.hysteresis + 6.5:
                        bonus[cell] = min(2.0, max(0.0, 0.25 * (prediction - margin)))
            if t < start_ns:
                ue.policy.observe(t, ue.serving, samples, ue.loads, {}, load_fallback=True,
                                  sample_times=ue.filtered_sources)
                ue.policy.eligible_since.clear()
                ue.policy.emitted = False
                reasons[imsi] = {"reason": "warmup"}
                continue
            evidence = ue.policy.observe(t, ue.serving, samples, ue.loads, bonus, load_fallback=True,
                                         sample_times=ue.filtered_sources)
            candidate = evidence.get("candidate_cell")
            evidence["forecast_bonus_db"] = bonus.get(candidate, 0)
```

## 14 · Hata metrikleri

**Doğrudan uygulanmış.** MAE=Σ|ŷ−y|/n; RMSE=√(Σ(ŷ−y)²/n). n geçerli etiket.

`metrics`. error ve observed; bağımsız test ve holdout. [Kaynak 86–96](ns-3-dev/scratch/handover-digital-twin/dataset/train.py#L86-L96)

```python
def metrics(table, actual, predicted):
    observed = np.isfinite(actual)
    if not np.any(observed):
        raise ValueError("No observed forecast targets")
    error = predicted[observed] - actual[observed]
    return {**ranking(table, actual, predicted), "samples": int(observed.sum()),
            "positive_targets": int(np.count_nonzero(actual[observed] > 0)),
            "zero_targets": int(np.count_nonzero(actual[observed] == 0)),
            "mae_db": float(np.mean(np.abs(error))), "rmse_db": float(np.sqrt(np.mean(error**2))),
            "sign_accuracy": float(np.mean(np.sign(predicted[observed]) == np.sign(actual[observed])))}

```

## 15 · HO başarısızlık oranı

**Henüz uygulanmamış.** F/N_attempt. F sonlandırılmış başarısız işlem, N_attempt tanımlanmış girişim kümesi.

`audit`. Kod hata kanıtı olan komutları sayar. Ret, çözümlenmemiş ve eksik iz kapsamı nedeniyle standart uçtan uca hata oranı uygulanmış sayılmaz. Joining timeout ve canlı denetim. [Kaynak 48–60](ns-3-dev/scratch/handover-digital-twin/research/long_audit.py#L48-L60)

```python
        events[row["decision_id"]].append(row)
    assert commands.keys() == events.keys()
    outcomes = Counter()
    commands_with_failure_trace = 0
    for decision, group in events.items():
        command = commands[decision]
        if start <= int(command["time_ns"]) < end:
            commands_with_failure_trace += any(
                event["event"] in {"failed", "failure_observed_at_stop", "gnb_failure"}
                for event in group)
        for event in group:
            assert all(event[key] == command[key] for key in ("imsi", "source_cell", "target_cell"))
            assert int(event["event_time_ns"]) >= int(command["time_ns"])
```

## 16 · Ping-pong oranı

**Doğrudan uygulanmış.** N_ters,≤1s/N_tamamlanan. Aynı UE iki ters yönde ve iki bitiş pencerede.

`main`. ping/handover. Kısa ziyaretin paydası visits_completed. 30 s sunum denetimi. [Kaynak 165–173](ns-3-dev/scratch/handover-digital-twin/research/plot_presentation_pilot.py#L165-L173)

```python
    axis.grid(axis="y",alpha=.2)
    axis.legend(ncol=2,loc="best",frameon=True,facecolor="white",framealpha=.95)
    save(figure,out,"slayt-02-rsrp")
    values=list(audits.values())
    figures = (
      ("handover", [("Tamamlanan handover",[v["handover"] for v in values]),
                   ("Ping-pong / tamamlanan HO (%)",[100*v["ping"]/v["handover"] for v in values]),
                   ("Kısa / gözlenen tamamlanmış ziyaret (%)",
                    [100*v["short"]/v["visits_completed"] for v in values])]),
```

## 17 · Goodput

**Doğrudan uygulanmış.** G=8ΣB_rx/T (bit/s). B_rx benzersiz alım baytı, T gözlem süresi.

`inspect`. bytes_rx ve end−start nanosaniye; sonuç Mbit/s. Canlı politika grafikleri. [Kaynak 55–73](ns-3-dev/scratch/handover-digital-twin/research/plot_presentation_pilot.py#L55-L73)

```python
    bytes_rx = 0
    delays = []
    for r in rows(run, "packet-rx"):
        if start <= int(r["rx_time_ns"]) < end and r["duplicate"] == "0":
            bytes_rx += int(r["bytes"])
            delays.append(int(r["delay_ns"])/1e6)
    usage = defaultdict(lambda:[0,0])
    for r in rows(run,"prb-slots"):
        if start <= int(r["time_ns"]) < end:
            total = usage[r["cell"]]
            total[0] += int(r["used_prb_symbols"])
            total[1] += int(r["available_prb_symbols"])
    resource = Path(str(run)+".resources").read_text()
    wall = re.search(r"Elapsed .*: ([0-9:.]+)", resource)[1]
    rss = int(re.search(r"Maximum resident set size \(kbytes\): (\d+)",resource)[1])
    return dict(handover=len(handovers), ping=ping, short=short, visits_completed=len(paired),
                visits_last=len(last), goodput=bytes_rx*8e3/(end-start), delay_ms=distribution(delays),
                prb_mean=sum(v[0] for v in usage.values())/sum(v[1] for v in usage.values()),
                prb_cell={k:a/b for k,(a,b) in usage.items() if b},
```

## 18 · Paket gecikmesi

**Doğrudan uygulanmış.** d=t_rx−t_tx. Başlık Tx zamanını taşır.

`QualityMetrics::OnPacket`. now, header.GetTs(), delay ve sequence. Canlı ve harici HO. [Kaynak 140–153](ns-3-dev/scratch/handover-digital-twin/quality-metrics.cc#L140-L153)

```cpp
    SeqTsHeader header;
    NS_ABORT_MSG_IF(packet->GetSize() < header.GetSerializedSize(), "Missing UDP SeqTsHeader");
    packet->PeekHeader(header);
    const auto now = Simulator::Now();
    const auto delay = now - header.GetTs();
    const bool unique = delivery.sequences.insert(header.GetSeq()).second;
    if (unique)
    {
        delivery.bytes += packet->GetSize();
        delivery.delayNs += delay.GetNanoSeconds();
    }
    m_packets << delivery.imsi << ',' << delivery.direction << ',' << header.GetSeq() << ','
              << header.GetTs().GetNanoSeconds() << ',' << now.GetNanoSeconds() << ','
              << delay.GetNanoSeconds() << ',' << packet->GetSize() << ',' << !unique << '\n';
```

## 19 · Paket teslimi

**Dolaylı olarak uygulanmış.** PDR=N_rx/N_tx=1−açık. N_rx benzersiz alım.

`QualityMetrics::Finish`. received, sent; kod açık oranını yazıyor. Koşu bitişindeki açık kuyrukta/uçuşta olan paketleri de içerir. [Kaynak 160–181](ns-3-dev/scratch/handover-digital-twin/quality-metrics.cc#L160-L181)

```cpp
    {
        const auto& flow = flows.at(i);
        const auto& delivery = m_delivery.at(i);
        const auto sent = flow.sender->GetTotalTx() / packetSize;
        const auto received = delivery.sequences.size();
        NS_ABORT_MSG_IF(received > sent, "More unique UDP receptions than accepted sends");
        m_qos << flow.imsi << ',' << flow.direction << ',' << flow.start.GetNanoSeconds() << ','
              << stop.GetNanoSeconds() << ',' << sent << ',' << received << ',' << sent - received
              << ',';
        if (sent > 0)
        {
            m_qos << double(sent - received) / sent;
        }
        m_qos << ',';
        if (stop > flow.start)
        {
            m_qos << 8.0 * delivery.bytes / (stop - flow.start).GetSeconds();
        }
        m_qos << ',';
        if (received > 0)
        {
            m_qos << delivery.delayNs / received;
```

## 20 · Protokol süreleri

**Doğrudan uygulanmış.** τ_prep=t_Command−t_Required; τ_exec=t_Notify−t_Command; τ_N3=t_hedefDL−t_Notify.

`elapsed / n2 ve rapor`. NGAP zamanları ve hedef GTP-U PCAP. N2 lab replay, radyo yürütme gecikmesi ayrı. [Kaynak 71–80](packetrusher-lab/analyze.py#L71-L80)

```python
report = dict(ngap={k:[str(x) for x in v] for k,v in markers.items()},
              n2_preparation_ms=n2("HandoverCommand","HandoverRequired"),
              n2_resource_allocation_ms=n2("HandoverRequestAcknowledge","HandoverRequest"),
              n2_emulated_execution_ms=n2("HandoverNotify","HandoverCommand"),
              notify_to_first_target_dl_ms=elapsed(paths[new_dl][0],markers["HandoverNotify"][0]),
              between_last_source_dl_first_target_dl_ms=elapsed(paths[new_dl][0],paths[old_dl][-1]),
              between_last_source_ul_first_target_ul_ms=elapsed(paths[new_ul][0],paths[old_ul][-1]),
              command_rtt_ms=(result["command_end_ns"]-result["command_start_ns"])/1e6,
              n3_paths=[dict(src=s,dst=d,teid=t,packets=len(v)) for (s,d,t),v in paths.items()],
              udp_sent=len(tx), udp_replies=len(rx), udp_missing_sequences=sorted(tx.keys()-rx.keys()),
```

## 21 · UMi yol kaybı ve kanal

**Dolaylı olarak uygulanmış.** Senaryo UMi ve ThreeGpp fabrikalarını bağlar. d₃D metre, f GHz, d_b kırılma mesafesi, h yükseklik. LOS PL₁=32,4+21 log₁₀ d₃D+20 log₁₀ f; PL₂=32,4+40 log₁₀ d₃D+20 log₁₀ f−9,5 log₁₀(d_b²+(h_BS−h_UT)²). NLOS = max(PL_LOS,22,4+35,3 log₁₀ d₃D+21,3 log₁₀ f−0,3(h_UT−1,5)). UMi tüm radyo kolları. [GetLossLos, 1470–1480](https://gitlab.com/nsnam/ns-3-dev/-/blob/d2add90b452d600cfb4859baed8e9ea633519447/src/propagation/model/three-gpp-propagation-loss-model.cc#L1470-1480) · [GetLossNlos, 1529–1531](https://gitlab.com/nsnam/ns-3-dev/-/blob/d2add90b452d600cfb4859baed8e9ea633519447/src/propagation/model/three-gpp-propagation-loss-model.cc#L1529-1531)

```cpp
loss = 32.4 + 21.0 * log10(distance3D) + 20.0 * log10(m_frequency / 1e9);
double loss = std::max(GetLossLos(a, b), plNlos);
```

Doppler fazı exp(jφ); φ zaman, f/c ve hızın geliş/gidiş doğrultusu bileşenlerinden hesaplanır. Kodda tempDoppler faz, cIndex küme. 0/5/20 ms kanal deneyi. Procedure A küme evrimi ve LOS yeniden çizimi ayrı. [Doppler, 273–280](https://gitlab.com/nsnam/ns-3-dev/-/blob/d2add90b452d600cfb4859baed8e9ea633519447/src/spectrum/model/three-gpp-spectrum-propagation-loss-model.cc#L273-280) · [Procedure A, 3843](https://gitlab.com/nsnam/ns-3-dev/-/blob/d2add90b452d600cfb4859baed8e9ea633519447/src/spectrum/model/three-gpp-channel-model.cc#L3843)

```cpp
doppler[cIndex] = std::complex(cos(tempDoppler), sin(tempDoppler));
```
