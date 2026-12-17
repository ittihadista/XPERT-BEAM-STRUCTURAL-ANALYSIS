import os
import numpy as np
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
import matplotlib.lines as mlines
from matplotlib.patches import Polygon
from matplotlib.transforms import blended_transform_factory

from engine import compute_net_load_profile, assign_point_load_numbers


class MplCanvas(FigureCanvas):
    def __init__(self, parent=None, width=10, height=8, dpi=120):
        fig = Figure(figsize=(width, height), dpi=dpi, facecolor='#ffffff')
        self.axes_beam = fig.add_subplot(311)
        self.axes_shear = fig.add_subplot(312, sharex=self.axes_beam)
        self.axes_moment = fig.add_subplot(313, sharex=self.axes_beam)
        super().__init__(fig)
        self.analysis_results = {'solved': False}
        self.spans, self.loads = [], []
        self.cantilevers = {'left': 0.0, 'right': 0.0}
        self.end_supports = {'left': 'pinned', 'right': 'pinned'}
        self.load_settings = {'mode': 'factored', 'gamma_D': 1.4, 'gamma_L': 1.7, 'envelope_enabled': False}
        self.parent_window = parent
        self.display_settings = {
            'sfd_color': "#1f77b4", 'sfd_hatch_enabled': True, 'sfd_hatch_spacing': 0.15, 'sfd_hatch_style': "Medium (0.15 m)",
            'bmd_color': "#d62728", 'bmd_hatch_enabled': True, 'bmd_hatch_spacing': 0.15, 'bmd_hatch_style': "Medium (0.15 m)",
            'pos_load_color': "#1b5e20", 'pos_load_hatch_enabled': True, 'load_hatch_pattern': '|'
        }
        self.hover_callback = None
        self.support_click_callback = None
        self._support_x_positions = []
        self.mpl_connect('motion_notify_event', self.on_mouse_move)
        self.mpl_connect('button_press_event', self.on_mouse_click)

    def draw_custom_hatch(self, ax, x_data, y_data, color, spacing, y_lower=None):
        if len(x_data) < 2 or spacing <= 0:
            return
        x_min, x_max = min(x_data), max(x_data)
        n_lines = int((x_max - x_min) / spacing) if spacing > 0 else 0
        if n_lines > 500:
            spacing = (x_max - x_min) / 500
        current_x = x_min
        while current_x <= x_max:
            y_val = np.interp(current_x, x_data, y_data)
            y_lo = np.interp(current_x, x_data, y_lower) if y_lower is not None else 0.0
            if abs(y_val - y_lo) < 1e-6:
                current_x += spacing
                continue
            ax.vlines(current_x, min(y_lo, y_val), max(y_lo, y_val),
                      color=color, linewidth=0.8, alpha=0.5)
            current_x += spacing

    def draw_results(self, spans, loads, cantilevers, analysis_results, end_supports=None, load_settings=None):
        self.spans, self.loads, self.cantilevers, self.analysis_results = spans, loads, cantilevers, analysis_results
        if end_supports is None:
            end_supports = getattr(self, 'end_supports', {'left': 'pinned', 'right': 'pinned'})
        self.end_supports = dict(end_supports)
        if load_settings is not None:
            self.load_settings = dict(load_settings)
        is_service = (self.load_settings.get('mode', 'factored') == 'service')

        fig = self.figure
        fig.clf()
        self.axes_beam = fig.add_subplot(311)
        self.axes_shear = fig.add_subplot(312, sharex=self.axes_beam)
        self.axes_moment = fig.add_subplot(313, sharex=self.axes_beam)
        fig.tight_layout(pad=4.2)
        for ax in [self.axes_beam, self.axes_shear, self.axes_moment]:
            ax.grid(False)

        if not spans and not cantilevers['left'] and not cantilevers['right']:
            self.axes_beam.set_title("Add spans and loads to start live analysis", fontsize=11, color='gray')
            for ax in [self.axes_beam, self.axes_shear, self.axes_moment]:
                ax.axis('off')
            self.draw()
            return

        c_left, c_right = float(cantilevers['left']), float(cantilevers['right'])
        total_length = c_left + sum(spans) + c_right
        x_pad = max(0.025 * total_length, 0.05)
        x_min_lim, x_max_lim = -x_pad, total_length + x_pad
        support_x = [c_left]
        for L in spans:
            support_x.append(support_x[-1] + float(L))
        self._support_x_positions = list(support_x)

        has_live_pt = is_service and any(
            l['type'] == 'point' and str(l.get('category', 'D')).upper() == 'L'
            for l in loads
        )

        profile = compute_net_load_profile(loads, total_length)
        _net_max_pos = 0.0
        _net_max_neg = 0.0
        for iv in profile:
            if iv['net'] > _net_max_pos:
                _net_max_pos = iv['net']
            if iv['net'] < _net_max_neg:
                _net_max_neg = iv['net']
        _max_abs = max(_net_max_pos, -_net_max_neg, 1e-9)
        _h_per_unit = (0.60 / _max_abs) if profile else 1.0
        _top = max(1.75 if has_live_pt else 1.45, _net_max_pos * _h_per_unit + (0.75 if has_live_pt else 0.55))
        _bot = min(-1.45 if has_live_pt else -1.35, _net_max_neg * _h_per_unit - 0.45)

        self.axes_beam.set_xlim(x_min_lim, x_max_lim)
        self.axes_beam.set_ylim(_bot, _top)
        fig_w_in, fig_h_in = fig.get_size_inches()
        ax_box = self.axes_beam.get_position()
        ax_w_in = max(fig_w_in * ax_box.width, 0.5)
        ax_h_in = max(fig_h_in * ax_box.height, 0.5)
        dx_per_dy = ((x_max_lim - x_min_lim) / ax_w_in) / ((_top - _bot) / ax_h_in)

        self.axes_beam.plot([0, total_length], [0, 0], color='black', lw=4, zorder=3)
        if spans:
            half_w = 0.14 * dx_per_dy
            tri_top, tri_bot = -0.04, -0.24
            hatch_bot = -0.32
            left_is_fixed = (self.end_supports.get('left', 'pinned') == 'fixed' and c_left == 0)
            right_is_fixed = (self.end_supports.get('right', 'pinned') == 'fixed' and c_right == 0)
            for idx_s, sx in enumerate(support_x):
                is_left_fixed = (idx_s == 0 and left_is_fixed)
                is_right_fixed = (idx_s == len(support_x) - 1 and right_is_fixed)
                if is_left_fixed or is_right_fixed:
                    wall_h = 0.26
                    wall_w = 0.13 * dx_per_dy
                    self.axes_beam.plot([sx, sx], [-wall_h, wall_h], color='black', lw=2.6, zorder=5)
                    dir_sign = -1.0 if is_left_fixed else 1.0
                    for hy in np.linspace(-wall_h + 0.04, wall_h - 0.04, 6):
                        self.axes_beam.plot([sx, sx + dir_sign * wall_w], [hy, hy - 0.08],
                                            color='#333333', lw=1.0, zorder=4)
                else:
                    tri = Polygon(
                        [(sx, tri_top), (sx - half_w, tri_bot), (sx + half_w, tri_bot)],
                        closed=True, facecolor='#5b9bd5', edgecolor='black', linewidth=1.1, zorder=4
                    )
                    self.axes_beam.add_patch(tri)
                    self.axes_beam.plot([sx - half_w * 1.35, sx + half_w * 1.35], [tri_bot, tri_bot],
                                        color='black', lw=1.1, zorder=4)
                    for hx in np.linspace(sx - half_w * 1.0, sx + half_w * 1.2, 4):
                        self.axes_beam.plot([hx, hx - half_w * 0.45], [tri_bot, hatch_bot],
                                            color='black', lw=0.9, zorder=4)

        if c_left > 0:
            self.axes_beam.text(c_left / 2.0, -0.42, f'LC = {c_left}m', ha='center', va='center', fontsize=8.5, fontweight='bold', color='#333333', bbox=dict(boxstyle='round,pad=0.18', fc='white', ec='none', alpha=0.85))
        curr_pos = c_left
        for i in range(len(spans)):
            self.axes_beam.text(curr_pos + spans[i] / 2.0, -0.42, f'L{i+1} = {spans[i]}m', ha='center', va='center', fontsize=8.5, fontweight='bold', color='#333333', bbox=dict(boxstyle='round,pad=0.18', fc='white', ec='none', alpha=0.85))
            curr_pos += spans[i]
        if c_right > 0:
            self.axes_beam.text(support_x[-1] + c_right / 2.0, -0.42, f'RC = {c_right}m', ha='center', va='center', fontsize=8.5, fontweight='bold', color='#333333', bbox=dict(boxstyle='round,pad=0.18', fc='white', ec='none', alpha=0.85))

        dist_load_hex = "#6b8e23"

        # ---- point loads: strictly vertical shaft + two-level non-overlapping labels ----
        _pt_numbers = assign_point_load_numbers(loads)
        _edge_margin = max(0.08 * total_length, 0.25)
        for idx_l, load in enumerate(loads):
            if load['type'] == 'point':
                _pt_n = _pt_numbers.get(idx_l, idx_l + 1)
                x, val = float(load['x']), float(load['val'])
                cat = str(load.get('category', 'D')).upper()
                is_live_lvl = (is_service and cat == 'L')
                over_dist = any(float(d['x1']) - 1e-9 <= x <= float(d['x2']) + 1e-9
                                for d in loads if d['type'] == 'dist')
                if is_live_lvl:
                    arrow_top = 1.28 if over_dist else 1.02
                else:
                    arrow_top = 0.92 if over_dist else 0.65
                color = '#d32f2f' if val >= 0 else '#e67e22'
                if x <= _edge_margin:
                    ha_pt = 'left'
                elif x >= total_length - _edge_margin:
                    ha_pt = 'right'
                else:
                    ha_pt = 'center'
                cat_tag = f" [{cat}]" if is_service else ""
                if val >= 0:
                    self.axes_beam.annotate(
                        '', xy=(x, 0.04), xytext=(x, arrow_top),
                        arrowprops=dict(arrowstyle="-|>,head_length=0.55,head_width=0.30",
                                        color=color, lw=1.6)
                    )
                    self.axes_beam.text(
                        x, arrow_top + 0.06, f'P{_pt_n}{cat_tag} = {val} kN',
                        ha=ha_pt, va='bottom', fontsize=9.0, color=color, fontweight='bold'
                    )
                else:
                    arrow_bot = -1.25 if is_live_lvl else -0.95
                    self.axes_beam.annotate(
                        '', xy=(x, -0.04), xytext=(x, arrow_bot),
                        arrowprops=dict(arrowstyle="-|>,head_length=0.55,head_width=0.30",
                                        color=color, lw=1.6)
                    )
                    self.axes_beam.text(
                        x, arrow_bot - 0.06, f'P{_pt_n}{cat_tag} = {val} kN',
                        ha=ha_pt, va='top', fontsize=9.0, color=color, fontweight='bold'
                    )

        # ---- distributed loads: clean olive-green fill, thin border & arrows ----
        for iv in profile:
            a, b, net, contribs = iv['x0'], iv['x1'], iv['net'], iv['contribs']
            if not contribs:
                continue
            span = b - a
            xs_arr = [(a + b) / 2.0] if span < 0.12 else \
                     np.linspace(a + 0.05, b - 0.05, max(3, int(span * 2)))
            acc = 0.0
            for (w, _col) in contribs:
                lo = acc
                acc += w
                hi = acc
                y_lo = lo * _h_per_unit
                y_hi = hi * _h_per_unit
                seg_col = dist_load_hex if w >= 0 else '#e67e22'
                self.axes_beam.fill_between([a, b], y_lo, y_hi, color=seg_col, alpha=0.25)
                self.axes_beam.plot([a, b], [y_hi, y_hi], color=seg_col, lw=1.4)
                self.axes_beam.plot([a, a], [y_lo, y_hi], color=seg_col, lw=1.4)
                self.axes_beam.plot([b, b], [y_lo, y_hi], color=seg_col, lw=1.4)
                self.axes_beam.plot([a, b], [y_lo, y_lo], color=seg_col, lw=0.8, alpha=0.5)
                if w >= 0:
                    for x_a in xs_arr:
                        self.axes_beam.annotate('', xy=(x_a, y_lo + 0.02), xytext=(x_a, y_hi),
                                                arrowprops=dict(arrowstyle="->", color=seg_col, lw=0.9))
                else:
                    for x_a in xs_arr:
                        self.axes_beam.annotate('', xy=(x_a, y_hi - 0.02), xytext=(x_a, y_lo),
                                                arrowprops=dict(arrowstyle="->", color=seg_col, lw=0.9))
            net_y = net * _h_per_unit
            lab_col = (dist_load_hex if net >= 0 else '#e67e22') if len(contribs) == 1 else "#b8860b"
            self.axes_beam.text((a + b) / 2.0, net_y + (0.10 if net >= 0 else -0.10),
                                f'w = {net:.1f} kN/m', ha='center',
                                va='bottom' if net >= 0 else 'top', fontsize=8.5,
                                color=lab_col, fontweight='bold',
                                bbox=dict(boxstyle='round,pad=0.15', fc='white', ec='none', alpha=0.9))

        reactions = analysis_results.get('reactions', {})
        if spans and analysis_results.get('solved', False):
            for i, x in enumerate(support_x):
                r_val = float(reactions.get(i + 1, 0.0))
                color = '#1b5e20' if r_val >= 0 else '#c62828'
                self.axes_beam.text(x, -0.98, f'R{i+1} = {r_val:.2f} kN', ha='center', va='center', color=color, fontsize=8.5, fontweight='bold', bbox=dict(boxstyle='round,pad=0.15', fc='white', ec='none', alpha=0.9))
                if r_val >= 0:
                    self.axes_beam.annotate('', xy=(x, -0.36), xytext=(x, -0.84),
                                            arrowprops=dict(arrowstyle="-|>,head_length=0.50,head_width=0.28",
                                                            color=color, lw=1.5))
                else:
                    self.axes_beam.annotate('', xy=(x, -0.84), xytext=(x, -0.36),
                                            arrowprops=dict(arrowstyle="-|>,head_length=0.50,head_width=0.28",
                                                            color=color, lw=1.5))

        beam_name = os.path.splitext(os.path.basename(self.parent_window.current_file_path))[0] if self.parent_window and getattr(self.parent_window, 'current_file_path', None) else "B1"
        is_envelope = bool(analysis_results.get('is_envelope', False))
        if is_envelope:
            n_cases = len(analysis_results.get('envelope_cases', []))
            title_str = f"Analysis of {beam_name} [Envelope - {n_cases} Cases]"
        else:
            title_str = f"Analysis of {beam_name}"
        self.axes_beam.text(0.0, 1.08, title_str, transform=self.axes_beam.transAxes, ha='left', va='bottom', fontsize=14, fontweight='bold', color='#003366')
        self.axes_beam.set_xlim(x_min_lim, x_max_lim)
        self.axes_beam.set_ylim(_bot, _top)
        self.axes_beam.axis('off')

        if not analysis_results.get('solved', False):
            self.axes_shear.text(0.0, 1.12, 'Shear Force Diagram - SFD (kN)', transform=self.axes_shear.transAxes, fontsize=9.0, fontweight='bold')
            self.axes_moment.text(0.0, 1.15, 'Bending Moment Diagram - BMD (kN.m)', transform=self.axes_moment.transAxes, fontsize=9.0, fontweight='bold')
            self.axes_shear.axis('off')
            self.axes_moment.axis('off')
            self.draw()
            return

        for ax in [self.axes_shear, self.axes_moment]:
            for spine in ax.spines.values():
                spine.set_visible(False)
            ax.set_xlim(x_min_lim, x_max_lim)

        drop_x_coords = set(support_x)
        for load in loads:
            if load['type'] == 'point':
                drop_x_coords.add(float(load['x']))
            elif load['type'] == 'dist':
                drop_x_coords.add(float(load['x1']))
                drop_x_coords.add(float(load['x2']))

        x_shear_full = np.array(analysis_results.get('x_shear_full', []))
        v_shear_full = np.array(analysis_results.get('v_shear_full', []))
        x_moment_full = np.array(analysis_results.get('x_moment_full', []))
        m_moment_full = np.array(analysis_results.get('m_moment_full', []))

        zero_shear_x_list = []
        if len(x_moment_full) > 1 and len(spans) > 0:
            for s_i in range(len(spans)):
                s_st, s_en = support_x[s_i], support_x[s_i + 1]
                mask = (x_moment_full >= s_st - 1e-9) & (x_moment_full <= s_en + 1e-9)
                if np.any(mask):
                    x_span = x_moment_full[mask]
                    m_span = m_moment_full[mask]
                    max_idx = int(np.argmax(m_span))
                    if m_span[max_idx] > 1e-2:
                        zc = float(x_span[max_idx])
                        if not any(abs(zc - sx) < 0.05 for sx in support_x):
                            zero_shear_x_list.append(zc)
            uniq = []
            for z in sorted(zero_shear_x_list):
                if not uniq or abs(z - uniq[-1]) > 0.02:
                    uniq.append(z)
            zero_shear_x_list = uniq
            for z in zero_shear_x_list:
                drop_x_coords.add(z)

        sorted_drop_x = sorted(list(drop_x_coords))

        def _cat(xv):
            if any(abs(xv - sx) < 1e-4 for sx in support_x):
                return 'support'
            if any(abs(xv - zz) < 1e-4 for zz in zero_shear_x_list):
                return 'zero'
            return 'other'
        cat_map = {round(xv, 6): _cat(xv) for xv in sorted_drop_x}

        fig.canvas.draw()
        box_beam = self.axes_beam.get_position()
        box_moment = self.axes_moment.get_position()
        y_top_fig = box_beam.y1
        y_axis_bottom_fig = box_moment.y0
        mh = box_moment.height
        Y_TEXT_HIGH = -0.08
        Y_TEXT_LOW = -0.20
        CONNECT_END = -0.03

        for xv in sorted_drop_x:
            pt_fig = self.axes_beam.transData.transform((xv, 0))
            x_fig = fig.transFigure.inverted().transform(pt_fig)[0]
            y_end_fig = y_axis_bottom_fig + CONNECT_END * mh
            line = mlines.Line2D([x_fig, x_fig], [y_end_fig, y_top_fig],
                                 transform=fig.transFigure, color='#9a9a9a',
                                 linestyle=':', alpha=0.75, lw=1.0)
            fig.add_artist(line)

        sfd_hex = self.display_settings.get('sfd_color', "#1f77b4")
        bmd_hex = self.display_settings.get('bmd_color', "#d62728")
        sfd_hatch_enabled = self.display_settings.get('sfd_hatch_enabled', True)
        bmd_hatch_enabled = self.display_settings.get('bmd_hatch_enabled', True)
        sfd_hatch_spacing = self.display_settings.get('sfd_hatch_spacing', 0.15)
        bmd_hatch_spacing = self.display_settings.get('bmd_hatch_spacing', 0.15)

        case_palette = ['#2e7d32', '#6a1b9a', '#ef6c00', '#00838f', '#ad1457', '#4e342e', '#1565c0', '#827717']
        case_curves = analysis_results.get('case_curves', [])
        env_display_mode = self.load_settings.get('envelope_display_mode', 'max_only')

        if len(x_shear_full) > 0:
            if is_envelope:
                v_max_arr = np.array(analysis_results.get('v_shear_max', v_shear_full))
                v_min_arr = np.array(analysis_results.get('v_shear_min', v_shear_full))
                v_pos = np.maximum(0.0, v_max_arr)
                v_neg = np.minimum(0.0, v_min_arr)
                self.axes_shear.fill_between(x_shear_full, 0, v_pos, color=sfd_hex, alpha=0.16)
                self.axes_shear.fill_between(x_shear_full, 0, v_neg, color=sfd_hex, alpha=0.16)
                if sfd_hatch_enabled:
                    self.draw_custom_hatch(self.axes_shear, x_shear_full, v_pos, sfd_hex, sfd_hatch_spacing)
                    self.draw_custom_hatch(self.axes_shear, x_shear_full, v_neg, sfd_hex, sfd_hatch_spacing)
                if env_display_mode == 'all_cases':
                    for idx_c, cc in enumerate(case_curves):
                        c_col = case_palette[idx_c % len(case_palette)]
                        self.axes_shear.plot(x_shear_full, cc['v'], color=c_col, lw=0.9, alpha=0.75, zorder=3)
                    self.axes_shear.plot(x_shear_full, v_max_arr, color=sfd_hex, lw=1.0, zorder=4)
                    self.axes_shear.plot(x_shear_full, v_min_arr, color=sfd_hex, lw=1.0, zorder=4)
                    self.axes_shear.vlines([x_shear_full[0], x_shear_full[-1]], [v_min_arr[0], v_min_arr[-1]], [v_max_arr[0], v_max_arr[-1]], color=sfd_hex, lw=1.0, zorder=4)
                else:
                    self.axes_shear.plot(x_shear_full, v_pos, color=sfd_hex, lw=1.0, zorder=4)
                    self.axes_shear.plot(x_shear_full, v_neg, color=sfd_hex, lw=1.0, zorder=4)
                    self.axes_shear.vlines([x_shear_full[0], x_shear_full[-1]], [v_neg[0], v_neg[-1]], [v_pos[0], v_pos[-1]], color=sfd_hex, lw=1.0, zorder=4)
                for x_p in support_x:
                    idx_l = int(np.argmin(np.abs(x_shear_full - (x_p - 1e-3))))
                    idx_r = int(np.argmin(np.abs(x_shear_full - (x_p + 1e-3))))
                    vmax_l, vmin_l = v_max_arr[idx_l], v_min_arr[idx_l]
                    vmax_r, vmin_r = v_max_arr[idx_r], v_min_arr[idx_r]
                    v_show_l = None
                    if x_p > 1e-3 and (abs(vmax_l) > 0.1 or abs(vmin_l) > 0.1):
                        v_show_l = vmin_l if abs(vmin_l) > abs(vmax_l) else vmax_l
                        self.axes_shear.annotate(f'{v_show_l:.1f}', (x_p, v_show_l), textcoords="offset points", xytext=(-4, 4 if v_show_l >= 0 else -11),
                                                 ha='right', fontsize=8.5, fontweight='bold', color=sfd_hex, bbox=dict(boxstyle='round,pad=0.12', fc='white', ec='none', alpha=0.85))
                    if x_p < total_length - 1e-3 and (abs(vmax_r) > 0.1 or abs(vmin_r) > 0.1):
                        v_show_r = vmax_r if abs(vmax_r) >= abs(vmin_r) else vmin_r
                        if v_show_l is None or abs(v_show_r - v_show_l) > 0.5:
                            self.axes_shear.annotate(f'{v_show_r:.1f}', (x_p, v_show_r), textcoords="offset points", xytext=(4, 4 if v_show_r >= 0 else -11),
                                                     ha='left', fontsize=8.5, fontweight='bold', color=sfd_hex, bbox=dict(boxstyle='round,pad=0.12', fc='white', ec='none', alpha=0.85))
            else:
                self.axes_shear.plot(x_shear_full, v_shear_full, color=sfd_hex, lw=1.0)
                self.axes_shear.fill_between(x_shear_full, 0, v_shear_full, color=sfd_hex, alpha=0.2)
                if sfd_hatch_enabled:
                    self.draw_custom_hatch(self.axes_shear, x_shear_full, v_shear_full, sfd_hex, sfd_hatch_spacing)
                self.axes_shear.vlines([x_shear_full[0], x_shear_full[-1]], 0, [v_shear_full[0], v_shear_full[-1]], color=sfd_hex, lw=1.0)
                for x_p in sorted_drop_x:
                    if cat_map[round(x_p, 6)] == 'zero':
                        continue
                    idx_left = int(np.argmin(np.abs(x_shear_full - (x_p - 1e-3))))
                    idx_right = int(np.argmin(np.abs(x_shear_full - (x_p + 1e-3))))
                    v_left, v_right = v_shear_full[idx_left], v_shear_full[idx_right]
                    has_left = (x_p > 1e-3 and abs(v_left) > 0.1)
                    if has_left:
                        self.axes_shear.annotate(f'{v_left:.1f}', (x_p, v_left), textcoords="offset points", xytext=(-4, 4 if v_left >= 0 else -11),
                                                 ha='right', fontsize=8.5, fontweight='bold', color=sfd_hex, bbox=dict(boxstyle='round,pad=0.12', fc='white', ec='none', alpha=0.85))
                    if x_p < total_length - 1e-3 and abs(v_right) > 0.1 and (not has_left or abs(v_right - v_left) > 0.5):
                        self.axes_shear.annotate(f'{v_right:.1f}', (x_p, v_right), textcoords="offset points", xytext=(4, 4 if v_right >= 0 else -11),
                                                 ha='left', fontsize=8.5, fontweight='bold', color=sfd_hex, bbox=dict(boxstyle='round,pad=0.12', fc='white', ec='none', alpha=0.85))

        self.axes_shear.plot([0, total_length], [0, 0], color=sfd_hex, lw=1.0)
        self.axes_shear.text(0.0, 1.12, 'Shear Force Diagram - SFD (kN)', transform=self.axes_shear.transAxes, fontsize=9.0, fontweight='bold')
        self.axes_shear.yaxis.set_visible(False)
        self.axes_shear.tick_params(labelbottom=False, bottom=False)

        if len(x_moment_full) > 0:
            if is_envelope:
                m_max_arr = np.array(analysis_results.get('m_moment_max', m_moment_full))
                m_min_arr = np.array(analysis_results.get('m_moment_min', m_moment_full))
                plot_m_max = -m_max_arr
                plot_m_min = -m_min_arr
                plot_hog = np.maximum(0.0, plot_m_min)
                plot_sag = np.minimum(0.0, plot_m_max)
                self.axes_moment.fill_between(x_moment_full, 0, plot_hog, color=bmd_hex, alpha=0.16)
                self.axes_moment.fill_between(x_moment_full, 0, plot_sag, color=bmd_hex, alpha=0.16)
                if bmd_hatch_enabled:
                    self.draw_custom_hatch(self.axes_moment, x_moment_full, plot_hog, bmd_hex, bmd_hatch_spacing)
                    self.draw_custom_hatch(self.axes_moment, x_moment_full, plot_sag, bmd_hex, bmd_hatch_spacing)
                if env_display_mode == 'all_cases':
                    for idx_c, cc in enumerate(case_curves):
                        c_col = case_palette[idx_c % len(case_palette)]
                        self.axes_moment.plot(x_moment_full, -np.array(cc['m']), color=c_col, lw=0.9, alpha=0.75, zorder=3)
                    self.axes_moment.plot(x_moment_full, plot_m_max, color=bmd_hex, lw=1.0, zorder=4)
                    self.axes_moment.plot(x_moment_full, plot_m_min, color=bmd_hex, lw=1.0, zorder=4)
                    self.axes_moment.vlines([x_moment_full[0], x_moment_full[-1]], [plot_m_max[0], plot_m_max[-1]], [plot_m_min[0], plot_m_min[-1]], color=bmd_hex, lw=1.0, zorder=4)
                else:
                    self.axes_moment.plot(x_moment_full, plot_hog, color=bmd_hex, lw=1.0, zorder=4)
                    self.axes_moment.plot(x_moment_full, plot_sag, color=bmd_hex, lw=1.0, zorder=4)
                    self.axes_moment.vlines([x_moment_full[0], x_moment_full[-1]], [plot_sag[0], plot_sag[-1]], [plot_hog[0], plot_hog[-1]], color=bmd_hex, lw=1.0, zorder=4)

                for i, x_supp in enumerate(support_x):
                    idx = int(np.argmin(np.abs(x_moment_full - x_supp)))
                    m_val = m_min_arr[idx]
                    plot_y = plot_m_min[idx]
                    offset_y = 5 if plot_y >= 0 else -12
                    self.axes_moment.annotate(f'{m_val:.2f}', (x_supp, plot_y), textcoords="offset points", xytext=(0, offset_y),
                                              ha='center', fontsize=8.5, fontweight='bold', color=bmd_hex, bbox=dict(boxstyle='round,pad=0.15', fc='white', ec='none', alpha=0.9))

                for s_i in range(len(spans)):
                    s_st, s_en = support_x[s_i], support_x[s_i + 1]
                    mask = (x_moment_full >= s_st) & (x_moment_full <= s_en)
                    if np.any(mask):
                        x_span, m_span = x_moment_full[mask], m_max_arr[mask]
                        max_idx = np.argmax(m_span)
                        max_m, peak_x = m_span[max_idx], x_span[max_idx]
                        if max_m > 1e-2:
                            plot_y_peak = -max_m
                            self.axes_moment.annotate(f'{max_m:.2f}', (peak_x, plot_y_peak), textcoords="offset points", xytext=(0, -12),
                                                      ha='center', fontsize=8.5, fontweight='bold', color=bmd_hex,
                                                      bbox=dict(boxstyle='round,pad=0.15', fc='white', ec='none', alpha=0.9))
            else:
                plot_m = [-m for m in m_moment_full]
                self.axes_moment.plot(x_moment_full, plot_m, color=bmd_hex, lw=1.0)
                self.axes_moment.fill_between(x_moment_full, 0, plot_m, color=bmd_hex, alpha=0.2)
                if bmd_hatch_enabled:
                    self.draw_custom_hatch(self.axes_moment, x_moment_full, plot_m, bmd_hex, bmd_hatch_spacing)
                self.axes_moment.vlines([x_moment_full[0], x_moment_full[-1]], 0, [plot_m[0], plot_m[-1]], color=bmd_hex, lw=1.0)

                for i, x_supp in enumerate(support_x):
                    idx = int(np.argmin(np.abs(x_moment_full - x_supp)))
                    m_val = m_moment_full[idx]
                    plot_y = plot_m[idx]
                    offset_y = 5 if plot_y >= 0 else -12
                    self.axes_moment.annotate(f'{m_val:.2f}', (x_supp, plot_y), textcoords="offset points", xytext=(0, offset_y),
                                              ha='center', fontsize=8.5, fontweight='bold', color=bmd_hex, bbox=dict(boxstyle='round,pad=0.15', fc='white', ec='none', alpha=0.9))

                for s_i in range(len(spans)):
                    s_st, s_en = support_x[s_i], support_x[s_i + 1]
                    mask = (x_moment_full >= s_st) & (x_moment_full <= s_en)
                    if np.any(mask):
                        x_span, m_span = x_moment_full[mask], m_moment_full[mask]
                        max_idx = np.argmax(m_span)
                        max_m, peak_x = m_span[max_idx], x_span[max_idx]
                        if max_m > 1e-2:
                            plot_y_peak = -max_m
                            self.axes_moment.annotate(f'{max_m:.2f}', (peak_x, plot_y_peak), textcoords="offset points", xytext=(0, -12),
                                                      ha='center', fontsize=8.5, fontweight='bold', color=bmd_hex,
                                                      bbox=dict(boxstyle='round,pad=0.15', fc='white', ec='none', alpha=0.9))

            y_min_cur, y_max_cur = self.axes_moment.get_ylim()
            span_y = max(abs(y_max_cur - y_min_cur), 1.0)
            self.axes_moment.set_ylim(min(y_min_cur, 0.0) - 0.22 * span_y, max(y_max_cur, 0.0) + 0.18 * span_y)

        self.axes_moment.plot([0, total_length], [0, 0], color=bmd_hex, lw=1.0)
        self.axes_moment.text(0.0, 1.15, 'Bending Moment Diagram - BMD (kN.m)', transform=self.axes_moment.transAxes, fontsize=9.0, fontweight='bold')
        self.axes_moment.yaxis.set_visible(False)
        self.axes_moment.tick_params(labelbottom=False, bottom=False)

        trans_blend = blended_transform_factory(self.axes_moment.transData, self.axes_moment.transAxes)
        COL_SUP, COL_ZS, COL_OTH = "#003366", "#e67e22", "#666666"

        for xv in sorted_drop_x:
            cat = cat_map[round(xv, 6)]
            if cat == 'support':
                col, ytxt = COL_SUP, Y_TEXT_LOW
                tick_top, tick_bot = Y_TEXT_HIGH - 0.02, Y_TEXT_LOW + 0.02
            elif cat == 'zero':
                col, ytxt = COL_ZS, Y_TEXT_HIGH
                tick_top, tick_bot = 0.0, Y_TEXT_HIGH + 0.02
            else:
                col, ytxt = COL_OTH, Y_TEXT_HIGH
                tick_top, tick_bot = 0.0, Y_TEXT_HIGH + 0.02
            self.axes_moment.plot([xv, xv], [tick_top, tick_bot], transform=trans_blend,
                                  color=col, lw=1.1, clip_on=False)
            self.axes_moment.text(xv, ytxt, f'{xv:.2f}', transform=trans_blend,
                                  ha='center', va='top', fontsize=8.2, fontweight='bold',
                                  color=col, clip_on=False)

        self.draw()

    def on_mouse_move(self, event):
        if not self.analysis_results.get('solved', False) or self.hover_callback is None or event.inaxes not in [self.axes_beam, self.axes_shear, self.axes_moment]:
            if self.hover_callback:
                self.hover_callback(None, None, None)
            return
        x_pos = event.xdata
        if x_pos is None:
            if self.hover_callback:
                self.hover_callback(None, None, None)
            return
        x_shear_full = np.array(self.analysis_results.get('x_shear_full', []))
        v_shear_full = np.array(self.analysis_results.get('v_shear_full', []))
        m_moment_full = np.array(self.analysis_results.get('m_moment_full', []))
        if len(x_shear_full) > 0:
            idx = int(np.argmin(np.abs(x_shear_full - x_pos)))
            if self.analysis_results.get('is_envelope', False):
                v_min = self.analysis_results.get('v_shear_min', v_shear_full)
                v_max = self.analysis_results.get('v_shear_max', v_shear_full)
                m_min = self.analysis_results.get('m_moment_min', m_moment_full)
                m_max = self.analysis_results.get('m_moment_max', m_moment_full)
                self.hover_callback(x_shear_full[idx], (v_min[idx], v_max[idx]), (m_min[idx], m_max[idx]))
            else:
                self.hover_callback(x_shear_full[idx], v_shear_full[idx], m_moment_full[idx])

    def on_mouse_click(self, event):
        if event.button != 1 or event.inaxes != self.axes_beam or event.xdata is None:
            return
        if not self.analysis_results.get('solved', False) or self.support_click_callback is None:
            return
        if not self._support_x_positions:
            return
        total_len = float(self.cantilevers.get('left', 0.0)) + sum(self.spans) + float(self.cantilevers.get('right', 0.0))
        tol = max(0.03 * total_len, 0.25)
        dists = [abs(event.xdata - sx) for sx in self._support_x_positions]
        min_idx = int(np.argmin(dists))
        if dists[min_idx] <= tol:
            self.support_click_callback(min_idx + 1, self._support_x_positions[min_idx])
