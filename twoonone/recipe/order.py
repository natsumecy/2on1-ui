"""The order the steps run in.

HISTORY and NEXT are the releases in order (each step names the release it came from); FINAL runs
last: the system cursors, the layouts rebuilt from stock (`native`), the nav pill move that edits
one of them, and the canonical clean-up.
"""
from . import applets, colours, cursors, dialogs, home, lock, overlay, rules

HISTORY = [
    home.nav_decide_animations,                   # v102-113
    home.nav_basics,                              # v119-129
    applets.applets_from_stock,                   # v130-138
    applets.friend_cards,                         # v140-145
    cursors.cursor_colours_and_user_select,       # v146-150
    home.nav_rings_and_applet_fixes,              # v152-153
    lock.lock_news_and_hud_digits,                # v154-157
    lock.hud_charging_bolt,                       # v158
    overlay.long_press_switches,                  # v160
    lock.lock_screen,                             # v161-166
    applets.online_dots_round,                    # v167-168
    colours.part_accent_overrides,                # v169
    applets.controller_charging_bolts,            # v170
    home.round_buttons_circles,                   # v171
    home.news_power_atlases,                      # v174-176
    home.nav_pill_and_big_rings,                  # v179
    applets.friend_list_online_dot,               # v181
    home.round_button_halos,                      # v183-184
    home.focus_radius_follow,                     # v188-193
    applets.no_avatar_pencil,                     # v194
    home.nav_press_flash,                         # v196
    home.nav_mask_and_halo,                       # v198
    applets.settings_user_card,                   # v200-201
    applets.flat_nav_columns,                     # v206
    home.nso_icon,                                # v209
]

NEXT = [
    applets.user_select_header_and_launcher_flash, # v211
    colours.online_green_and_launcher_ring,       # v212
    home.launcher_flash_size,                     # v213
    lock.lock_hud_digits,                         # v219
    home.nav_icon_baseline,                       # v221
    overlay.overlay_rainbow_cursors_and_meter,    # v222
    applets.meter_track_ends,                     # v224
    colours.online_counts_green,                  # v226
    applets.settings_footer_line,                 # v227
    applets.played_with_cards,                    # v228
    applets.switch_proportions,                   # v232
    colours.applet_backgrounds,                   # v233
    colours.leave_fader,                          # v235
    colours.online_zero_grey,                     # v236
    lock.lock_greys,                              # v238
    colours.palette_backgrounds,                  # v239, v243
    colours.dim_overlay,                          # v240, v243
    colours.divider_lines,                        # v242, v243
    colours.other_lines,                          # v243
    colours.cards_and_green,                      # v245
    overlay.toast_float,                          # v249, v257, v261
    dialogs.dialog_radius,                        # v250, v258
    dialogs.sheet_dim_and_header_lines,           # v251
    applets.settings_logos,                       # v252
    colours.divider_fade,                         # v244, v254
    colours.option_header_line,                   # v255
    colours.line_colour_slots,                    # v256
    home.launcher_circle,                         # v259-260
    home.title_font,                              # v262
    home.nav_names,                               # v263-264
    colours.accent_borders,                       # v268
    dialogs.dialog_line_1px,                      # v269
    home.game_card_icons,                         # v270
    overlay.toast_darker_and_volume_track,        # v271-v273
    overlay.miniset_plate,                        # v273
    overlay.toast_plate_opacity,                  # v274
    overlay.toast_edge,                           # v275
    overlay.toast_edge_1px,                       # v276
    overlay.toast_tight_edge,                     # v277
    overlay.toast_plain_content,                  # v278
    overlay.toast_three_slice,                    # v279
    overlay.toast_slices_down,                    # v280
    overlay.charging_bolt_outline,                # v281
    overlay.toast_linear_alpha,                   # v282
    overlay.toast_plate_218,                      # v283
    overlay.toast_edge_1080,                      # v284
]

FINAL = [
    cursors.cursors,
    cursors.rainbow_cursors,
    rules.native,
    home.nav_pill_in_rdtbase,                     # v246
    rules.canonical,
]

STEPS = HISTORY + NEXT + FINAL
