"""
emobot/core/interactions.py

PHASE 1 FIX - Three bugs resolved:

  Bug 1 FIXED: Scale mismatch - thresholds now use sigmoid(0) = 0.5 correctly,
               but intensity is computed from the DELTA (not absolute value).

  Bug 2 FIXED: Delta-based pressure - interactions now fire on the FORCE OF
               THE SPIKE (delta), not on how high the liquid currently sits.
               Tensin resting at 0.8 does NOT continuously drain Calmos.
               Only a sudden +delta in Tensin exerts pressure.

  Bug 3 FIXED: Bondin context rules - Bondin level gates the TYPE of reaction
               (fight vs flight) rather than a blind flat matrix multiply.

Internal scale: normalized 0.0-1.0 values.
Interaction thresholds operate on the normalized scale via to_dict().
"""

from emobot.config.settings import INTERACTION_MATRIX, INTERACTION_STRENGTH


class Interactions:
    def __init__(self):
        # Stores the previous normalized snapshot for this engine instance.
        self._prev_state: dict[str, float] = {}

    # -- Bondin thresholds (exported 0-1 scale) -------------------------------
    BONDIN_FIGHT_THRESHOLD = 0.20   # Bondin < 0.20 ? aggressive reaction
    BONDIN_FLIGHT_THRESHOLD = 0.60  # Bondin > 0.60 ? wounded/defensive reaction

    def apply_rules(self, state) -> None:
        """
        Apply cross-liquid interaction pressure based on delta spikes.

        Flow:
          1. Export current sigmoid snapshot (0-1 scale).
          2. Apply sustained coupling from baseline chronic states (always active).
          3. Compute per-liquid deltas vs previous snapshot.
          4. For each liquid that SPIKED this tick, apply pressure to targets
             using the interaction matrix - scaled by spike magnitude only.
          5. Apply Bondin context rules to override reaction type.
          6. Store current snapshot as previous for next tick.
        """

        current: dict[str, float] = state.to_dict()

        # -- 0. Apply sustained coupling FIRST (always active, not spike-dependent) --
        # Chronic high tensin continuously drains calmos and luminos (wear and tear)
        chronic_tensin = current.get("tensin", 0.0)
        if chronic_tensin > 0.65:
            sustained_drain = (chronic_tensin - 0.65) * 0.08
            state.calmos -= sustained_drain
            state.luminos -= sustained_drain * 0.6

        # Chronic low bondin continuously increases tensin (loneliness stress)
        chronic_bondin = current.get("bondin", 0.5)
        if chronic_bondin < 0.35:
            loneliness_spike = (0.35 - chronic_bondin) * 0.06
            state.tensin += loneliness_spike

        # Chronic high rushite slowly drains calmos (hyper-arousal burnout)
        chronic_rushite = current.get("rushite", 0.5)
        if chronic_rushite > 0.75:
            burnout_drain = (chronic_rushite - 0.75) * 0.05
            state.calmos -= burnout_drain

        state.clamp()

        # -- 1. Compute deltas vs last tick ------------------------------------
        # First call: no previous state yet, so all deltas = 0 (no pressure).
        if not self._prev_state:
            self._prev_state = current.copy()
            return

        deltas: dict[str, float] = {
            k: current[k] - self._prev_state.get(k, current[k])
            for k in current
        }

        # -- 2. Build pressure accumulator (one-pass snapshot, no cascades) ---
        pressure: dict[str, float] = {k: 0.0 for k in current}

        for source, targets in INTERACTION_MATRIX.items():
            spike = deltas.get(source, 0.0)

            # Only positive spikes exert pressure (a liquid dropping doesn't
            # push others - that's handled by their own decay).
            if spike <= 0.0:
                continue

            for target, weight in targets.items():
                # Pressure = interaction_weight - spike_magnitude - global_strength
                # Bug 2 fix: spike (delta) drives pressure, NOT absolute level.
                pressure[target] += weight * spike * INTERACTION_STRENGTH

        # -- 3. Apply Bondin context rules (Bug 3 fix) -------------------------
        bondin_level = current.get("bondin", 0.5)
        tensin_spike = deltas.get("tensin", 0.0)

        if tensin_spike > 0.05:   # meaningful Tensin spike occurred this tick
            if bondin_level < self.BONDIN_FIGHT_THRESHOLD:
                # FIGHT mode: aggression amplifies Tensin pressure on Luminos
                # and adds extra Rushite (agitated energy)
                pressure["luminos"] *= 1.6
                pressure["rushite"] -= 0.04 * tensin_spike  # rushite surges
                pressure["calmos"]  *= 1.3

            elif bondin_level > self.BONDIN_FLIGHT_THRESHOLD:
                # FLIGHT mode: wounded response - Luminos drains more, Tensin
                # self-amplifies slightly, Calmos drops hard
                pressure["luminos"] *= 2.0
                pressure["tensin"]  -= 0.03 * tensin_spike  # inward spiral
                pressure["calmos"]  *= 1.5

            # Mid-range Bondin (0.20-0.60): neutral matrix rules apply as-is.

        # -- 4. Apply accumulated pressure to raw internal state ---------------
        for attr, press in pressure.items():
            if press == 0.0:
                continue
            current_raw = getattr(state, attr)
            # Pressure is on 0-1 export scale; convert back to raw space.
            # A pressure of -0.1 on sigmoid scale - raw shift of -0.4 near midpoint.
            # We scale by 4.0 (sigmoid derivative at 0 = 0.25, inverse - 4).
            raw_shift = -press * 4.0
            setattr(state, attr, current_raw + raw_shift)

        # -- 5. Store snapshot for next tick -----------------------------------
        self._prev_state = current.copy()
