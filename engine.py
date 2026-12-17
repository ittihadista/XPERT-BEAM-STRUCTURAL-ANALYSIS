import os
import sys
import numpy as np

APP_NAME = "Xpert Beam Analysis"
APP_VERSION = "1.0.1"
APP_TAG = ""


def resource_path(filename):
    """Resolve asset path cleanly in both dev mode and PyInstaller _MEIPASS bundles."""
    base = getattr(sys, '_MEIPASS', os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, filename)

# Earthy / muted structural-engineering palette (for distributed-load segments)
LOAD_PALETTE = [
    "#6b8e23",  # 0 olive green (primary)
    "#556b2f",  # 1 dark olive green
    "#795548",  # 2 earthy brown (taupe)
    "#5f6a72",  # 3 slate / lead grey
    "#8b5e34",  # 4 sienna / trap brown
    "#3b5323",  # 5 dark forest green
    "#6e6e6e",  # 6 medium charcoal grey
    "#a0785a",  # 7 light tan / sand
    "#4f5b4a",  # 8 grey-green
]


def assign_point_load_numbers(loads):
    """Assign 1-based display numbers to point loads, sharing the same number
    for paired Dead/Live loads (matching pair_id or co-located D/L at same x)."""
    numbers = {}
    pair_map = {}
    loc_cat_map = {}
    next_num = 1
    for idx, l in enumerate(loads):
        if l.get('type') != 'point':
            continue
        pid = l.get('pair_id')
        if pid is not None:
            key = str(pid)
            if key not in pair_map:
                pair_map[key] = next_num
                next_num += 1
            numbers[idx] = pair_map[key]
        else:
            cat = str(l.get('category', '')).upper()
            rx = round(float(l['x']), 4)
            if cat in ('D', 'L') and rx in loc_cat_map and cat not in loc_cat_map[rx][1]:
                num = loc_cat_map[rx][0]
                loc_cat_map[rx][1].add(cat)
                numbers[idx] = num
            else:
                num = next_num
                next_num += 1
                numbers[idx] = num
                if cat in ('D', 'L'):
                    loc_cat_map[rx] = (num, {cat})
    return numbers


def get_factored_loads(loads, load_settings=None):
    """Return a copy of loads with values scaled by load factors when in
    'service' mode (gamma_D for 'D', gamma_L for 'L'). In 'factored' mode,
    values are returned unchanged (factor = 1.0)."""
    if not load_settings or load_settings.get('mode', 'factored') != 'service':
        return [dict(l) for l in loads]

    gamma_d = float(load_settings.get('gamma_D', 1.4))
    gamma_l = float(load_settings.get('gamma_L', 1.7))
    factored = []
    for l in loads:
        nl = dict(l)
        cat = str(nl.get('category', 'D')).upper()
        factor = gamma_l if cat == 'L' else gamma_d
        nl['val'] = float(nl['val']) * factor
        factored.append(nl)
    return factored


def compute_net_load_profile(loads, total_length):
    """Sweep-line: split the beam at every distributed-load breakpoint and, for
    each contiguous interval, return the algebraic NET intensity plus the ordered
    list of contributing (w, color) segments (signed)."""
    dist = [l for l in loads if l['type'] == 'dist']
    if not dist or total_length <= 0:
        return []
    pts = {0.0, float(total_length)}
    for l in dist:
        x1 = max(0.0, min(float(l['x1']), total_length))
        x2 = max(0.0, min(float(l['x2']), total_length))
        if x2 > x1:
            pts.add(x1)
            pts.add(x2)
    pts = sorted(pts)
    intervals = []
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        if b - a < 1e-9:
            continue
        mid = 0.5 * (a + b)
        contribs, net = [], 0.0
        for k, l in enumerate(dist):
            x1 = max(0.0, min(float(l['x1']), total_length))
            x2 = max(0.0, min(float(l['x2']), total_length))
            if x1 - 1e-9 <= mid <= x2 + 1e-9:
                w = float(l['val'])
                contribs.append((w, LOAD_PALETTE[k % len(LOAD_PALETTE)]))
                net += w
        intervals.append({'x0': a, 'x1': b, 'net': net, 'contribs': contribs})
    return intervals


def extract_span_data(spans, loads, cantilevers):
    """Map global coordinates (including left cantilever offset) into span-local
    load arrays (W1, P1) and cantilever end actions (CL_m, CL_f, CR_m, CR_f)."""
    NS = len(spans)
    if NS < 1:
        return 0, [], np.zeros((1, 1, 1)), np.zeros((1, 1, 1)), 0.0, 0.0, 0.0, 0.0
    c_left, c_right = float(cantilevers['left']), float(cantilevers['right'])
    L = [0.0] + [float(x) for x in spans]
    W1, P1 = np.zeros((NS + 5, 55, 5)), np.zeros((NS + 5, 55, 4))
    span_starts = [c_left]
    for l_val in spans:
        span_starts.append(span_starts[-1] + float(l_val))
    CL_moment = CL_force = CR_moment = CR_force = 0.0

    for load in loads:
        if load['type'] == 'dist':
            w_val, d_st, d_en = float(load['val']), float(load['x1']), float(load['x2'])
            if c_left > 0 and d_st < c_left:
                overlap_st, overlap_en = d_st, min(d_en, c_left)
                len_c = overlap_en - overlap_st
                if len_c > 0:
                    f_c = w_val * len_c
                    arm_c = c_left - (overlap_st + len_c / 2.0)
                    CL_force += f_c
                    CL_moment += f_c * arm_c
            right_start_x = span_starts[-1]
            if c_right > 0 and d_en > right_start_x:
                overlap_st, overlap_en = max(d_st, right_start_x), d_en
                len_c = overlap_en - overlap_st
                if len_c > 0:
                    f_c = w_val * len_c
                    arm_c = (overlap_st + len_c / 2.0) - right_start_x
                    CR_force += f_c
                    CR_moment += f_c * arm_c
            for i in range(1, NS + 1):
                s_st, s_en = span_starts[i - 1], span_starts[i]
                overlap_st, overlap_en = max(d_st, s_st), min(d_en, s_en)
                if overlap_st < overlap_en:
                    for j in range(1, 50):
                        if W1[i, j, 1] == 0:
                            W1[i, j, 1], W1[i, j, 2], W1[i, j, 3] = w_val, overlap_st - s_st, overlap_en - overlap_st
                            break
        elif load['type'] == 'point':
            p_val, p_x = float(load['val']), float(load['x'])
            if c_left > 0 and p_x < c_left:
                CL_force += p_val
                CL_moment += p_val * (c_left - p_x)
            right_start_x = span_starts[-1]
            if c_right > 0 and p_x > right_start_x:
                CR_force += p_val
                CR_moment += p_val * (p_x - right_start_x)
            for i in range(1, NS + 1):
                s_st, s_en = span_starts[i - 1], span_starts[i]
                if i == NS:
                    is_inside = (s_st <= p_x <= s_en)
                else:
                    is_inside = (s_st <= p_x < s_en - 1e-9) or np.isclose(p_x, s_st, atol=1e-6)
                if is_inside:
                    for j in range(1, 50):
                        if P1[i, j, 1] == 0:
                            P1[i, j, 1], P1[i, j, 2] = p_val, p_x - s_st
                            break
                    break
    return NS, L, W1, P1, CL_moment, CL_force, CR_moment, CR_force


def _solve_factored_beam(spans, factored_loads, cantilevers, end_supports=None):
    """Core Slope-Deflection solver for a single factored load case."""
    if end_supports is None:
        end_supports = {'left': 'pinned', 'right': 'pinned'}
    NS, L, W1, P1, CL_m, CL_f, CR_m, CR_f = extract_span_data(spans, factored_loads, cantilevers)
    if NS < 1:
        return {
            'solved': False, 'reactions': {},
            'x_shear_full': [], 'v_shear_full': [],
            'x_moment_full': [], 'm_moment_full': [], 'Mus': []
        }

    II2 = [1.0] * (NS + 10)
    K2 = [0.0] * (NS + 2)
    for i in range(1, NS + 1):
        K2[i] = II2[i] / L[i]
    D, E = [0.0] * (NS + 3), [0.0] * (NS + 3)
    D[1], E[1] = 4.0 * K2[1], 2.0 * K2[1]
    for i in range(2, NS + 1):
        D[i], E[i] = 4.0 * (K2[i - 1] + K2[i]), 2.0 * K2[i]
    D[NS + 1], E[NS + 1] = 4.0 * K2[NS], 0.0

    FL, FR = [0.0] * (NS + 2), [0.0] * (NS + 2)
    for i in range(1, NS + 1):
        for j in range(1, 50):
            if W1[i, j, 1] != 0:
                ww = W1[i, j, 1] * W1[i, j, 3]
                Aa = W1[i, j, 2]
                Ll = L[i]
                Cc = W1[i, j, 3]
                Ss_val = Aa + Cc / 2.0
                Tt = Ll - Ss_val
                FL[i] += ww * ((Ss_val * (Tt * Tt)) + (Ss_val - 2.0 * Tt) * (Cc * Cc) / 12.0) / (Ll * Ll)
                FR[i] += ww * ((Tt * (Ss_val * Ss_val)) + (Tt - 2.0 * Ss_val) * (Cc * Cc) / 12.0) / (Ll * Ll)
        for j in range(1, 50):
            if P1[i, j, 1] != 0:
                ww = P1[i, j, 1]
                Aa = P1[i, j, 2]
                Ll = L[i]
                Ss_val = Aa
                Tt = Ll - Ss_val
                FL[i] += ww * (Ss_val * (Tt * Tt)) / (Ll * Ll)
                FR[i] += ww * (Tt * (Ss_val * Ss_val)) / (Ll * Ll)

    F = [0.0] * (NS + 3)
    F[1] = CL_m - FL[1]
    for i in range(2, NS + 1):
        F[i] = FR[i - 1] - FL[i]
    F[NS + 1] = FR[NS] - CR_m

    left_fixed = (end_supports.get('left', 'pinned') == 'fixed' and float(cantilevers['left']) == 0)
    right_fixed = (end_supports.get('right', 'pinned') == 'fixed' and float(cantilevers['right']) == 0)
    if left_fixed:
        D[1], E[1], F[1] = 1.0, 0.0, 0.0
    if right_fixed:
        E[NS] = 0.0
        D[NS + 1], E[NS + 1], F[NS + 1] = 1.0, 0.0, 0.0

    R_rot, d_temp, f_temp = [0.0] * (NS + 3), [0.0] * (NS + 3), [0.0] * (NS + 3)
    d_temp[1], f_temp[1] = D[1], F[1]
    for i in range(2, NS + 2):
        if abs(d_temp[i - 1]) < 1e-12:
            raise ValueError("Singular stiffness matrix - check beam geometry.")
        m = E[i - 1] / d_temp[i - 1]
        d_temp[i] = D[i] - m * E[i - 1]
        f_temp[i] = F[i] - m * f_temp[i - 1]
    R_rot[NS + 1] = f_temp[NS + 1] / d_temp[NS + 1]
    for i in range(NS, 0, -1):
        R_rot[i] = (f_temp[i] - E[i] * R_rot[i + 1]) / d_temp[i]

    ML, MR, Mus = [0.0] * (NS + 2), [0.0] * (NS + 2), [0.0] * (NS + 3)
    for i in range(1, NS + 1):
        ML[i] = (4.0 * R_rot[i] + 2.0 * R_rot[i + 1]) * K2[i] + FL[i]
        MR[i] = (2.0 * R_rot[i] + 4.0 * R_rot[i + 1]) * K2[i] - FR[i]
    Mus[1] = -ML[1] if left_fixed else -CL_m
    for i in range(1, NS):
        Mus[i + 1] = MR[i]
    Mus[NS + 1] = MR[NS] if right_fixed else -CR_m

    RRR, RRL, RA = [0.0] * (NS + 2), [0.0] * (NS + 2), [0.0] * (NS + 3)
    for i in range(1, NS + 1):
        RRR1, RRL1 = -(ML[i] + MR[i]) / L[i], (ML[i] + MR[i]) / L[i]
        RRL2 = RRR2 = RRR3 = RRL3 = 0.0
        for j in range(1, 50):
            if W1[i, j, 1] != 0:
                q_w, Dd_w = W1[i, j, 1], W1[i, j, 3]
                Aa_w, Bb_w = W1[i, j, 2] + Dd_w / 2.0, L[i] - (W1[i, j, 2] + Dd_w / 2.0)
                RRL2 += (q_w * Dd_w * Bb_w / L[i])
                RRR2 += (q_w * Dd_w * Aa_w / L[i])
        for j in range(1, 50):
            if P1[i, j, 1] != 0:
                q_p, Aa_p = P1[i, j, 1], P1[i, j, 2]
                Bb_p = L[i] - Aa_p
                RRR3 += (q_p * Aa_p / L[i])
                RRL3 += (q_p * Bb_p / L[i])
        RRR[i], RRL[i] = -(RRR1 + RRR2 + RRR3), RRL1 + RRL2 + RRL3

    RA[1] = RRL[1] + CL_f
    for i in range(1, NS):
        RA[i + 1] = RRL[i + 1] - RRR[i]
    RA[NS + 1] = -RRR[NS] + CR_f
    reactions_dict = {i: float(RA[i]) for i in range(1, NS + 2)}

    c_left, c_right = float(cantilevers['left']), float(cantilevers['right'])
    total_len = c_left + sum(spans) + c_right
    num_pts = min(max(int(1000 * total_len) + 1, 500), 25000)
    x_full = np.linspace(0, total_len, num_pts)
    v_full, m_full = np.zeros_like(x_full), np.zeros_like(x_full)
    support_x = [c_left]
    for l_val in spans:
        support_x.append(support_x[-1] + float(l_val))
    for idx, x_pos in enumerate(x_full):
        v_val, m_val = 0.0, 0.0
        if left_fixed and x_pos >= support_x[0]:
            m_val += float(Mus[1])
        for s_i, s_x in enumerate(support_x):
            if x_pos >= s_x:
                v_val += float(RA[s_i + 1])
                m_val += float(RA[s_i + 1]) * (x_pos - s_x)
        for load in factored_loads:
            if load['type'] == 'point' and x_pos >= float(load['x']):
                v_val -= float(load['val'])
                m_val -= float(load['val']) * (x_pos - float(load['x']))
            elif load['type'] == 'dist' and x_pos > float(load['x1']):
                eff_len = min(x_pos, float(load['x2'])) - float(load['x1'])
                if eff_len > 0:
                    f_w = float(load['val']) * eff_len
                    v_val -= f_w
                    m_val -= f_w * ((x_pos - float(load['x1'])) - eff_len / 2.0)
        v_full[idx], m_full[idx] = v_val, m_val

    return {
        'solved': True,
        'is_envelope': False,
        'reactions': reactions_dict,
        'x_shear_full': list(x_full),
        'v_shear_full': list(v_full),
        'x_moment_full': list(x_full),
        'm_moment_full': list(m_full),
        'Mus': Mus,
        'factored_loads': factored_loads,
    }


def _build_beam_segments(spans, cantilevers):
    """Return ordered (label, x_start, x_end) segments across the beam."""
    c_left = float(cantilevers.get('left', 0.0))
    c_right = float(cantilevers.get('right', 0.0))
    segments = []
    cur = 0.0
    if c_left > 0:
        segments.append(('LC', cur, cur + c_left))
        cur += c_left
    for i, l_val in enumerate(spans):
        L_f = float(l_val)
        segments.append((f'Span {i + 1}', cur, cur + L_f))
        cur += L_f
    if c_right > 0:
        segments.append(('RC', cur, cur + c_right))
    return segments


def _generate_pattern_cases(spans, cantilevers):
    """Generate deduplicated Live Load pattern cases as (case_name, active_segment_indices)."""
    segments = _build_beam_segments(spans, cantilevers)
    c_left = float(cantilevers.get('left', 0.0))
    c_right = float(cantilevers.get('right', 0.0))
    NS = len(spans)
    span_seg_indices = [idx for idx, (lbl, _, _) in enumerate(segments) if lbl.startswith('Span ')]
    lc_idx = 0 if c_left > 0 else None
    rc_idx = (len(segments) - 1) if c_right > 0 else None

    raw_cases = []
    # 1. All Loaded
    raw_cases.append(("All Spans & Cantilevers Loaded", set(range(len(segments)))))
    # 2. Dead Only
    raw_cases.append(("Dead Load Only (No Live Load)", set()))

    # 3. Odd Spans + alternating cantilevers
    odd_set = {span_seg_indices[i] for i in range(0, NS, 2)}
    if rc_idx is not None and NS % 2 == 0:
        odd_set.add(rc_idx)
    raw_cases.append(("Odd Spans Loaded", odd_set))

    # 4. Even Spans + alternating cantilevers
    even_set = {span_seg_indices[i] for i in range(1, NS, 2)}
    if lc_idx is not None:
        even_set.add(lc_idx)
    if rc_idx is not None and NS % 2 == 1:
        even_set.add(rc_idx)
    raw_cases.append(("Even Spans Loaded", even_set))

    # 5. Adjacent Spans over each interior support k (1 .. NS-1)
    for k in range(1, NS):
        adj_set = {span_seg_indices[k - 1], span_seg_indices[k]}
        for j in range(k - 3, -1, -2):
            adj_set.add(span_seg_indices[j])
        if lc_idx is not None and (k - 1) % 2 == 1:
            adj_set.add(lc_idx)
        for j in range(k + 2, NS, 2):
            adj_set.add(span_seg_indices[j])
        if rc_idx is not None and (NS - 1 - k) % 2 == 1:
            adj_set.add(rc_idx)
        raw_cases.append((f"Adjacent Spans {k} & {k + 1} (Support {k + 1})", adj_set))

    # 6. Cantilever cases
    if lc_idx is not None:
        lc_set = {lc_idx} | {span_seg_indices[i] for i in range(1, NS, 2)}
        if rc_idx is not None and NS % 2 == 1:
            lc_set.add(rc_idx)
        raw_cases.append(("Left Cantilever + Alternating Spans", lc_set))
    if rc_idx is not None:
        rc_set = {rc_idx} | {span_seg_indices[i] for i in range(NS - 2, -1, -2)}
        if lc_idx is not None and NS % 2 == 1:
            rc_set.add(lc_idx)
        raw_cases.append(("Right Cantilever + Alternating Spans", rc_set))

    seen = set()
    unique_cases = []
    for name, aset in raw_cases:
        key = frozenset(aset)
        if key not in seen:
            seen.add(key)
            unique_cases.append((name, aset, segments))
    return unique_cases


def _filter_loads_for_pattern(loads, active_set, segments, gamma_d, gamma_l):
    """Apply 100% factored Dead loads everywhere and clip/filter factored Live loads
    to active segment intervals."""
    active_intervals = [(segments[idx][1], segments[idx][2]) for idx in sorted(active_set)]
    case_loads = []
    for load in loads:
        cat = str(load.get('category', 'D')).upper()
        if cat != 'L':
            nl = dict(load)
            nl['val'] = float(nl['val']) * gamma_d
            case_loads.append(nl)
        else:
            val_f = float(load['val']) * gamma_l
            if load['type'] == 'point':
                px = float(load['x'])
                if any(a - 1e-9 <= px <= b + 1e-9 for a, b in active_intervals):
                    nl = dict(load)
                    nl['val'] = val_f
                    case_loads.append(nl)
            elif load['type'] == 'dist':
                x1, x2 = float(load['x1']), float(load['x2'])
                for a, b in active_intervals:
                    ov_st, ov_en = max(x1, a), min(x2, b)
                    if ov_en - ov_st > 1e-9:
                        case_loads.append({
                            'type': 'dist', 'x1': ov_st, 'x2': ov_en,
                            'val': val_f, 'category': 'L'
                        })
    return case_loads


def solve_envelope_beam(spans, loads, cantilevers, end_supports=None, load_settings=None):
    """Solve continuous beam across all Live Load Patterning cases and aggregate
    governing min/max SFD, BMD, and support reactions."""
    if end_supports is None:
        end_supports = {'left': 'pinned', 'right': 'pinned'}
    if load_settings is None:
        load_settings = {'mode': 'service', 'gamma_D': 1.4, 'gamma_L': 1.7, 'envelope_enabled': True}

    has_live = any(str(l.get('category', 'D')).upper() == 'L' for l in loads)
    if len(spans) < 1 or not has_live:
        return _solve_factored_beam(spans, get_factored_loads(loads, load_settings), cantilevers, end_supports)

    gamma_d = float(load_settings.get('gamma_D', 1.4))
    gamma_l = float(load_settings.get('gamma_L', 1.7))
    pattern_cases = _generate_pattern_cases(spans, cantilevers)

    v_max = v_min = m_max = m_min = x_grid = None
    reactions_max, reactions_min = {}, {}
    mus_max, mus_min = None, None
    case_names = []
    case_curves = []

    for case_name, active_set, segments in pattern_cases:
        case_loads = _filter_loads_for_pattern(loads, active_set, segments, gamma_d, gamma_l)
        res = _solve_factored_beam(spans, case_loads, cantilevers, end_supports)
        if not res.get('solved', False):
            continue
        case_names.append(case_name)
        case_curves.append({
            'name': case_name,
            'v': list(res['v_shear_full']),
            'm': list(res['m_moment_full']),
        })
        vx = np.array(res['v_shear_full'])
        mx = np.array(res['m_moment_full'])
        if x_grid is None:
            x_grid = res['x_shear_full']
            v_max, v_min = vx.copy(), vx.copy()
            m_max, m_min = mx.copy(), mx.copy()
            reactions_max = dict(res['reactions'])
            reactions_min = dict(res['reactions'])
            mus_max = list(res['Mus'])
            mus_min = list(res['Mus'])
        else:
            v_max = np.maximum(v_max, vx)
            v_min = np.minimum(v_min, vx)
            m_max = np.maximum(m_max, mx)
            m_min = np.minimum(m_min, mx)
            for k, rv in res['reactions'].items():
                reactions_max[k] = max(reactions_max[k], rv)
                reactions_min[k] = min(reactions_min[k], rv)
            for i in range(len(res['Mus'])):
                mus_max[i] = max(mus_max[i], res['Mus'][i])
                mus_min[i] = min(mus_min[i], res['Mus'][i])

    if x_grid is None:
        return {
            'solved': False, 'is_envelope': False, 'reactions': {},
            'x_shear_full': [], 'v_shear_full': [],
            'x_moment_full': [], 'm_moment_full': [], 'Mus': []
        }

    return {
        'solved': True,
        'is_envelope': True,
        'reactions': reactions_max,
        'reactions_max': reactions_max,
        'reactions_min': reactions_min,
        'x_shear_full': list(x_grid),
        'v_shear_full': list(v_max),
        'v_shear_max': list(v_max),
        'v_shear_min': list(v_min),
        'x_moment_full': list(x_grid),
        'm_moment_full': list(m_max),
        'm_moment_max': list(m_max),
        'm_moment_min': list(m_min),
        'Mus': mus_min,
        'Mus_max': mus_max,
        'Mus_min': mus_min,
        'envelope_cases': case_names,
        'case_curves': case_curves,
    }


def _compute_service_reaction_breakdown(spans, loads, cantilevers, end_supports, load_settings, res):
    """Compute per-support unfactored Dead, Live, Service Total, and Factored reactions."""
    NS = len(spans)
    is_service = bool(load_settings and load_settings.get('mode', 'factored') == 'service')
    is_env = bool(res.get('is_envelope', False))
    breakdown = {}
    if not is_service:
        for i in range(1, NS + 2):
            r_u = float(res.get('reactions', {}).get(i, 0.0))
            breakdown[i] = {'R_factored': r_u}
        return breakdown

    gamma_d = float(load_settings.get('gamma_D', 1.4))
    gamma_l = float(load_settings.get('gamma_L', 1.7))
    dead_loads = [dict(l) for l in loads if str(l.get('category', 'D')).upper() != 'L']
    live_loads = [dict(l) for l in loads if str(l.get('category', 'D')).upper() == 'L']

    res_d = _solve_factored_beam(spans, dead_loads, cantilevers, end_supports)
    res_l = _solve_factored_beam(spans, live_loads, cantilevers, end_supports)
    r_d_map = res_d.get('reactions', {})
    r_l_map = res_l.get('reactions', {})

    for i in range(1, NS + 2):
        r_d = float(r_d_map.get(i, 0.0))
        r_l = float(r_l_map.get(i, 0.0))
        r_u = float(res.get('reactions', {}).get(i, 0.0))
        entry = {
            'R_dead': r_d,
            'R_live_all': r_l,
            'R_service_total': r_d + r_l,
            'R_factored': r_u,
        }
        if is_env:
            r_ult_max = float(res.get('reactions_max', {}).get(i, r_u))
            r_ult_min = float(res.get('reactions_min', {}).get(i, r_u))
            entry['R_ult_max'] = r_ult_max
            entry['R_ult_min'] = r_ult_min
            if abs(gamma_l) > 1e-12:
                entry['R_live_max'] = (r_ult_max - gamma_d * r_d) / gamma_l
                entry['R_live_min'] = (r_ult_min - gamma_d * r_d) / gamma_l
            else:
                entry['R_live_max'] = 0.0
                entry['R_live_min'] = 0.0
        breakdown[i] = entry
    return breakdown


def solve_continuous_beam(spans, loads, cantilevers, end_supports=None, load_settings=None):
    """Solve continuous beam using Slope-Deflection Method (single-case or Envelope)."""
    if end_supports is None:
        end_supports = {'left': 'pinned', 'right': 'pinned'}
    is_service = bool(load_settings and load_settings.get('mode', 'factored') == 'service')
    env_on = bool(load_settings and load_settings.get('envelope_enabled', load_settings.get('enable_envelope', False)))
    if is_service and env_on:
        res = solve_envelope_beam(spans, loads, cantilevers, end_supports, load_settings)
    else:
        factored_loads = get_factored_loads(loads, load_settings)
        res = _solve_factored_beam(spans, factored_loads, cantilevers, end_supports)
    if res.get('solved', False):
        res['reactions_breakdown'] = _compute_service_reaction_breakdown(
            spans, loads, cantilevers, end_supports, load_settings, res
        )
    else:
        res['reactions_breakdown'] = {}
    return res


def generate_calculation_report(spans, loads, cantilevers, end_supports, section_properties, analysis_results, load_settings=None):
    """Generate the step-by-step academic Slope-Deflection calculation report."""
    factored_loads = get_factored_loads(loads, load_settings)
    NS, L, W1, P1, CL_m, CL_f, CR_m, CR_f = extract_span_data(spans, factored_loads, cantilevers)
    c_left, c_right = float(cantilevers['left']), float(cantilevers['right'])
    sp = section_properties
    mode_str = "Service Loads" if (load_settings and load_settings.get('mode') == 'service') else "Factored Loads"
    factor_info = (
        f" (gamma_D = {load_settings.get('gamma_D', 1.4):.2f}, gamma_L = {load_settings.get('gamma_L', 1.7):.2f})"
        if (load_settings and load_settings.get('mode') == 'service') else " (Factor = 1.00)"
    )

    lines = [
        "==========================================================================",
        f"          {APP_NAME.upper()} - STEP-BY-STEP ACADEMIC REPORT      ",
        "                  CONTINUOUS BEAM ANALYSIS (SLOPE-DEFLECTION METHOD)      ",
        "==========================================================================\n",
        "SECTION 1: THEORETICAL FRAMEWORK",
        "--------------------------------------------------------------------------",
        "1.1 Fundamental Slope-Deflection Equations:",
        "    For any span (ij) with length L, flexural rigidity EI, subject to end",
        "    rotations (theta_i, theta_j) and chord rotation (psi = delta / L):",
        "",
        "    M_ij = FEM_ij + (2 * E * I / L) * [ 2 * theta_i + theta_j - 3 * psi ]",
        "    M_ji = FEM_ji + (2 * E * I / L) * [ 2 * theta_j + theta_i - 3 * psi ]",
        "",
        "    Variable Definitions:",
        "    -------------------",
        "    M_ij   : Internal bending moment at end i of span ij (kN.m)",
        "    M_ji   : Internal bending moment at end j of span ij (kN.m)",
        "    FEM_ij : Fixed-End Moment at end i due to external loads on span (kN.m)",
        "    FEM_ji : Fixed-End Moment at end j due to external loads on span (kN.m)",
        "    E      : Modulus of Elasticity of the beam material (MPa)",
        "    I      : Moment of Inertia of the beam cross-section (m⁴)",
        "    L      : Length of the span between supports i and j (m)",
        "    theta_i: Rotation (slope) at joint i (radians)",
        "    theta_j: Rotation (slope) at joint j (radians)",
        "    psi    : Chord rotation due to support settlement (psi = 0 for unyielding supports)",
        "    K_ij   : Relative flexural stiffness of span ij (K_ij = I / L)",
        "",
        "1.2 Joint Equilibrium Condition:",
        "    At any continuous joint 'j', the algebraic sum of all internal end",
        "    moments meeting at that joint must equal zero: sum(M_j) = M_ji + M_jk = 0\n",
        "1.3 Support Reactions Calculation:",
        "    After determining final end moments, support reactions are calculated",
        "    using static equilibrium equations: R = R_simple + (M_left + M_right) / L\n",
        "==========================================================================",
        "SECTION 2: NUMERICAL COMPUTATIONS",
        "==========================================================================",
        f"2.0 Section & Material Properties:",
        f"    - Width (B) = {sp['B']:.3f} m  |  Height (H) = {sp['H']:.3f} m  |  Area (A) = {sp['A']:.4f} m²",
        f"    - Concrete fc' = {sp['fc']:.1f} MPa  |  Steel Fy = {sp['fy']:.0f} MPa",
        f"    - Elastic Modulus (E) = {sp['E']:.2f} MPa  |  Moment of Inertia (I) = {sp['I']:.6f} m⁴",
        f"    - Load Input Mode: {mode_str}{factor_info}\n",
        f"2.1 Beam Geometry: NS = {NS} | Left Cantilever = {c_left:.2f} m | Right Cantilever = {c_right:.2f} m",
        f"    - End Support Conditions: Left = {end_supports.get('left', 'pinned').capitalize()} | Right = {end_supports.get('right', 'pinned').capitalize()}"
    ]
    for i in range(1, NS + 1):
        lines.append(f"    - Span #{i} Length (L{i}) = {L[i]:.2f} m  |  Relative Stiffness K{i} = {1.0/L[i]:.4f} * EI")
    lines.append(f"\n2.2 Cantilever End Moments: M_LC = {CL_m:.2f} kN.m  |  M_RC = {CR_m:.2f} kN.m")
    lines.append("\n2.3 Fixed-End Moments (FEMs) Calculations:")
    FL, FR = [0.0] * (NS + 2), [0.0] * (NS + 2)
    for i in range(1, NS + 1):
        lines.append(f"    [Span #{i} (L{i} = {L[i]:.2f}m)]:")
        for j in range(1, 50):
            if W1[i, j, 1] != 0:
                ww = W1[i, j, 1] * W1[i, j, 3]
                Aa = W1[i, j, 2]
                Ll = L[i]
                Cc = W1[i, j, 3]
                Ss_val = Aa + Cc / 2.0
                Tt = Ll - Ss_val
                fl_add = ww * ((Ss_val * (Tt * Tt)) + (Ss_val - 2.0 * Tt) * (Cc * Cc) / 12.0) / (Ll * Ll)
                fr_add = ww * ((Tt * (Ss_val * Ss_val)) + (Tt - 2.0 * Ss_val) * (Cc * Cc) / 12.0) / (Ll * Ll)
                FL[i] += fl_add
                FR[i] += fr_add
                lines.append(f"      • Dist Load w={W1[i,j,1]:.2f} kN/m -> FEM_Left = {fl_add:.2f} kNm, FEM_Right = {fr_add:.2f} kNm")
        for j in range(1, 50):
            if P1[i, j, 1] != 0:
                ww = P1[i, j, 1]
                Aa = P1[i, j, 2]
                Ll = L[i]
                Ss_val = Aa
                Tt = Ll - Ss_val
                fl_add = ww * (Ss_val * (Tt * Tt)) / (Ll * Ll)
                fr_add = ww * (Tt * (Ss_val * Ss_val)) / (Ll * Ll)
                FL[i] += fl_add
                FR[i] += fr_add
                lines.append(f"      • Point Load P={P1[i,j,1]:.2f} kN  -> FEM_Left = {fl_add:.2f} kNm, FEM_Right = {fr_add:.2f} kNm")
        lines.append(f"      => Total FEM_L{i} = {FL[i]:.2f} kN.m | Total FEM_R{i} = {FR[i]:.2f} kN.m\n")

    lines.append("2.4 Final Support Bending Moments (After solving equilibrium equations):")
    Mus = analysis_results.get('Mus', [])
    for i in range(1, NS + 2):
        lines.append(f"    - Support #{i} Final Moment (M{i}) = {Mus[i]:.2f} kN.m")

    lines.append("\n2.5 Support Vertical Reactions (R):")
    reactions = analysis_results.get('reactions', {})
    for i in range(1, NS + 2):
        lines.append(f"    - Support #{i} Total Vertical Reaction (R{i}) = {float(reactions.get(i, 0.0)):.2f} kN")

    lines.append("\n2.6 Maximum Positive Span Moments:")
    x_moment_full = np.array(analysis_results.get('x_moment_full', []))
    m_moment_full = np.array(analysis_results.get('m_moment_full', []))
    support_x = [c_left]
    for l_val in spans:
        support_x.append(support_x[-1] + float(l_val))
    for s_i in range(NS):
        s_st, s_en = support_x[s_i], support_x[s_i + 1]
        mask = (x_moment_full >= s_st) & (x_moment_full <= s_en)
        if np.any(mask):
            x_span, m_span = x_moment_full[mask], m_moment_full[mask]
            max_idx = np.argmax(m_span)
            lines.append(f"    - Span #{s_i+1} Max Positive Moment = {m_span[max_idx]:.2f} kN.m (at x = {x_span[max_idx] - s_st:.2f} m from support #{s_i+1})")

    if analysis_results.get('is_envelope', False):
        env_cases = analysis_results.get('envelope_cases', [])
        r_max = analysis_results.get('reactions_max', {})
        r_min = analysis_results.get('reactions_min', {})
        m_min_arr = np.array(analysis_results.get('m_moment_min', []))
        m_max_arr = np.array(analysis_results.get('m_moment_max', []))
        gd = float(load_settings.get('gamma_D', 1.4)) if load_settings else 1.4
        gl = float(load_settings.get('gamma_L', 1.7)) if load_settings else 1.7
        lines.append("\n==========================================================================")
        lines.append("SECTION 3: ENVELOPE ANALYSIS SUMMARY (LIVE LOAD PATTERNING)")
        lines.append("==========================================================================")
        lines.append(f"    - Load Factors: gamma_D = {gd:.2f}  |  gamma_L = {gl:.2f}")
        lines.append(f"    - Total Pattern Cases Evaluated: {len(env_cases)}")
        for idx_c, cname in enumerate(env_cases, 1):
            lines.append(f"        {idx_c}. {cname}")
        lines.append("\n3.1 Governing Support Reactions (R_min / R_max):")
        for i in range(1, NS + 2):
            lines.append(f"    - Support #{i}: R_min = {float(r_min.get(i, 0.0)):.2f} kN  |  R_max = {float(r_max.get(i, 0.0)):.2f} kN")
        lines.append("\n3.2 Governing Support Negative Moments (M_neg_max):")
        for i, sx in enumerate(support_x):
            idx_s = int(np.argmin(np.abs(x_moment_full - sx)))
            lines.append(f"    - Support #{i + 1} (x = {sx:.2f} m): M_neg_max = {m_min_arr[idx_s]:.2f} kN.m")
        lines.append("\n3.3 Governing Span Positive Moments (M_pos_max):")
        for s_i in range(NS):
            s_st, s_en = support_x[s_i], support_x[s_i + 1]
            mask = (x_moment_full >= s_st) & (x_moment_full <= s_en)
            if np.any(mask):
                x_span, m_span = x_moment_full[mask], m_max_arr[mask]
                max_idx = int(np.argmax(m_span))
                lines.append(f"    - Span #{s_i + 1}: M_pos_max = {m_span[max_idx]:.2f} kN.m (at x = {x_span[max_idx] - s_st:.2f} m from support #{s_i + 1})")

    lines.append("\n==========================================================================")
    lines.append("                       END OF CALCULATION REPORT                          ")
    lines.append("==========================================================================")
    return "\n".join(lines)
