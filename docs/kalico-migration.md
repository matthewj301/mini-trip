# Tri-Zero clean Kalico install

The active `printer.cfg` now uses local Kalico configuration and Doomcube's
reviewed lifecycle. RatOS is not loaded. This is an offline source migration;
the rebuilt machine has not been commissioned or print-tested.

## Install state (2026-10-14, host `pi@tri-zero.local`, 192.168.30.82 since DHCP moved it off .80)

Kalico `v2026.10.00-98-ga6796621`, Moonraker, Mainsail and klipper_tmc_autotune are installed; Octopus Pro H723,
EBB36 v1.2 and the Klipper Expander are Katapult-flashed and connected by USB. `~/printer_data/config` is a git checkout of this repo's `main` (set up 2026-10-19; the Pi has a GitHub deploy key). A daily
cron job (`5 4 * * *`: `git add .; git commit -m 'automated backup'; git push`, the fleet standard) commits and pushes Pi-side
changes, including `klipper-variables.cfg` and `SAVE_CONFIG` output. Update the Pi with `git pull` there; do not rsync into it. Since 2026-10-20 a second cron job (`*/10 * * * *`, `git pull --rebase --autostash`) pulls `main` automatically, and the 04:05 backup now pulls before pushing; both share a `flock` on `/tmp/config-git.lock`. A pull never restarts Klipper: run `RESTART` to load new config. Pull log: `/tmp/config-pull.log`.
The pre-deploy stub config is backed up in `~/config-backup-20261014`.
Layout follows the fleet (K3D/Doomcube):

- `printer.cfg`: entrypoint, `_PRINTER_VARS`, absolute includes, SAVE_CONFIG block.
- `custom/mcus/`: one file per board (serials, pin aliases, MCU temp sensors). Expander MOSFET0-3 = PA0-PA3.
- `custom/tri-zero/` (fleet layout, as `custom/doomcube/`): `tri-zero.cfg`, `hardware.cfg`, `limits.cfg`, `steppers.cfg` + `steppers/{xy,z}/`, `sensorless-homing/`. `custom/default_includes.cfg` owns persistence and pause/resume; `custom/mcus/rpi.cfg` owns `[virtual_sdcard]`.
- `custom/fans/`, `custom/sensors/`, `custom/macros/`, `custom/tuning/`.
- Persistence is `klipper-variables.cfg` (fresh install; legacy RatOS keys dropped). `mainsail.cfg` is not included
  (the fleet macros own PAUSE/RESUME/CANCEL_PRINT). KAMP is not used (fallback purge).
- TMC Autotune is enabled. Shake&Tune (`~/klippain_shaketune`, linked into `klippy/extras`) is installed and
  its update_manager is in `moonraker.conf` (2026-12-17). `resonance.cfg` and `shaketune.cfg` are included (S&T
  refuses to load without `[resonance_tester]`). The EBB36 was reflashed 2026-12-17 via katapult-helper (board
  `ebb36-gen1`) with `CONFIG_WANT_ADXL345=y` added to `~/printer_data/firmware_configs/ebb36_gen1.config`; the
  pre-change config is `ebb36_gen1.config.bak-20261217-noadxl`. First AXES_SHAPER_CALIBRATION (2026-12-17): Y MZV @ 55.8 Hz
  (clean single 58.1 Hz peak, max accel 9160); X MZV @ 67.2 Hz is not trusted because the EBB36 mount is 45 deg off
  (a new mount is to be printed; see `resonance.cfg`). The saved X MZV 77.2 / Y EI 73.6 are still the earlier build's values. The Octopus ADXL inherited from RatOS was removed.

Installed-version checks (2026-10-19): Kalico parses the full config and compiles every template (69); `scripts/verify_migration.py`
and the 11 recorder regressions pass on the host (they need the Pi's absolute `/home/pi/...` includes, so run them there from
`~/printer_data/config/scripts` with `/home/pi/klippy-env/bin/python`). Klipper reaches `ready` with all three boards connected.
The 2026-10-14 `ADC out of range` shutdowns are resolved: the bed and EBB36 hotend sensors are wired and read plausible values.
The EBB36 has previously hung the Pi at boot when attached; unplug it before rebooting, replug, then `FIRMWARE_RESTART`.

Added 2026-10-19: BTT SFS V2.0 on Octopus (`custom/sensors/sfs.cfg`; switch `PG12`, motion `PG13`, aliases in
`custom/mcus/octopus-pro-h723.cfg`; `PG13` doubles as the unused `z0_diag_pin`). ZeroClick probe moved to EBB36 `PA4`
(alias `toolboard_t0:probe_pin`, pull-up, polarity unchanged). Parsed and `ready` on the host; sensor polarity and probe
attach/detach states not yet exercised.
Bed wired and enabled (`[heater_bed]`, watermark control until an attended `PID_CALIBRATE`; thermistor reads room temp).
Hotend now uses MPC: `custom/hotends/tk.cfg` is identical to Doomcube's (same hotend/heater/PT1000; `heater_power 80`,
`cooling_fan: fan`, max_temp 500) and is the single owner of hotend model/limits; `hardware.cfg` keeps only wiring
(pins, pull-up). The stale earlier-build extruder PID block was removed from SAVE_CONFIG. MPC is uncalibrated: run
`MPC_CALIBRATE HEATER=extruder FAN_BREAKPOINTS=7` attended (heats to 200 C) before any hotend heating. Doomcube's saved
MPC constants were deliberately not copied. Pi tuning from vcore3 is staged in `scripts/rpi-tune.sh` (not yet applied; needs reboot).

Assumptions needing physical confirmation:

- Chamber thermistor on Octopus T0 (PF4): reads a plausible ~25 C NTC 100K value; type assumed
  `NTC 100K MGB18-104F39050L32`. PF3 and PF5 read open.
- Fan headers are confirmed (live `SET_FAN_SPEED` test, 2026-10-19; aliases in `custom/mcus/octopus-pro-h723.cfg`): FAN0 PA8 deck bay
  electronics, FAN1 PE5 chamber filter, FAN2 PD12 + FAN3 PD13 aux part cooling, FAN4 PD14 + FAN5 PD15 motor cooling;
  Expander MOSFET2 (PA2) + MOSFET3 (PA3) stepper-driver fans (MOSFET0/1 tested empty).
- Retained earlier-build values (currents, 50,000 mm/s2, PID, probe offset, input shaper, skew) are not requalified.

## Ownership and retained hardware

Board pin aliases live in `custom/mcus/`; drivers, extruder and kinematics in `custom/tri-zero/hardware.cfg`,
with Z drivers owned by `custom/tri-zero/steppers/z/steppers.cfg`. Rapidburner, Sherpa Mini 10T, triple-Z, fan and limit
profiles remain authoritative. RatOS files were removed.

The entire `SAVE_CONFIG` block is unchanged except the removed bed PID block (see Install state): PID, probe offset,
mesh, input shaper and skew profiles remain calibration history. The old saved
mesh named `ratos` is not automatically loaded. Existing limits (including
50,000 mm/s²) and calibration numbers describe the earlier build; they are not
newly qualified values for the rebuild.

ZeroClick keeps the original physical route:

- Attach: `(1,100) -> (1,118) -> (28,118) -> (28,100) -> (1,100)`.
- Detach: `(1,100) -> (28,100) -> (28,118) -> (1,118) -> (1,100)`.

It reads the probe after `QUERY_PROBE` executes: triggered means detached; open
means attached. Docking requires XY homing, raises clearance when Z is known,
and verifies the resulting probe state. Probe-operation wrappers own attachment
and detachment; there are no moving `activate_gcode`/`deactivate_gcode` hooks.
A failed probe operation stops without attempting a blind dock move.
`PROBE_CALIBRATE` detaches and returns to the successful post-probe position for
manual calibration. Sensorless homing retains the effective root currents
(X: 0.82 A, Y: 0.69 A), applies them to both CoreXY motors, and restores both
configured run currents and acceleration on error or success.

## Lifecycle and slicer compatibility

New profiles can call:

```gcode
PRINT_START HOTEND_TEMP=260 BED_TEMP=100 MATERIAL=ABS TOOL=0
PRINT_END
```

The legacy `START_PRINT EXTRUDER_TEMP=... BED_TEMP=... INITIAL_TOOL=...` alias
remains, including comma-separated temperature lists and its former `M83`
relative-extrusion contract. `END_PRINT` also remains. New `PRINT_START` callers
must set their intended extrusion mode in slicer start G-code.

Startup warms the nozzle to 150°C for probing, uses the interruptible SD hold,
then performs tilt, final Z home, adaptive mesh, final nozzle heating and a small
line purge. The saved skew profile is applied only after probing/purge. There
is no Beacon, fake `T0`, mandatory KAMP or MMU dependency. Nonzero slicer filament
slots are ignored when no enabled tool system exists. The guarded MMU paths are
available if Happy Hare is installed/configured later; this machine has no MMU
hardware configuration or MMU qualification today.

No chamber sensor is configured. A positive `TARGET_CHAMBER_TEMP` or legacy
`CHAMBER_TEMP` fails preflight before startup heat/motion. Soak defaults to zero
until a rebuild-specific policy is selected. Bed-controlled cooldown remains
available for warp-prone materials. Normal completion retains Z motor support;
cancellation shuts heaters down and cancels SD before optional cleanup, without
homing or parking. Notifications are local console messages until a Moonraker
notifier is configured.

## Verification and commissioning

Source validation:

```sh
python scripts/verify_migration.py --kalico-source /path/to/kalico
KALICO_SOURCE=/path/to/kalico python -m unittest discover -s scripts -p test_migration.py
```

Jinja2 is required. The verifier uses Kalico's real include/SAVE_CONFIG parser
and compiles every active G-code template; it does not instantiate firmware
modules or connect to MCUs. Recorder regressions exercise docking checks,
homing failure cleanup, calibration return position, startup temperature,
slicer compatibility and cancellation order.

After the hardware is available, commissioning still needs board/pin and heater
checks, probe switch polarity and dock clearance, sensorless homing, all three
Z directions, tilt/probe repeatability, fresh Z offset/PID as appropriate, and
start/pause/resume/cancel/timeout/print tests. Test the unknown-Z clearance hop
with the bed away from its travel limit. Revalidate the retained motion limits,
input shaping and extrusion calibration for the rebuild before using them at
full performance.

Reference source inspected: local Kalico `84a4105726e22c5c15943e791b5cdb3beff52e77`
(configuration parser, homing override, probe/manual probe, safe-Z homing), and
RatOS configuration `7582e8cc0d9a89f282d29b24a2b36e0c9e97419c` for inherited
Voron V0.1 bed thermistor and sensorless behavior. The local printer profiles,
not the upstream defaults, supply physical docking geometry and overrides.

## Display (2026-10-19)

HelixScreen v1.0.5 (`curl -sSL https://releases.helixscreen.org/install.sh | sh`, systemd service `helixscreen`, install dir
`~/helixscreen`, config dir `~/printer_data/config/helixscreen/`, Moonraker update-manager entry) drives the 800x480 HDMI-A-2
panel. KlipperScreen is not installed (`KlipperScreen.conf` in this repo is unused). Rotation is `display.rotate: 0` in
`~/helixscreen/config/settings.json` (changed from 180 on 2026-12-06; software rotation is the only option because DRM has no
hardware rotation here). That file lives in the install dir and is not in the git backup. The USB touch controller is a
QDtech MPI5001 (`event4`, USB 0484:5750) inside the panel; it enumerates minutes after the Pi boots (2026-12-06: Pi up 09:34:50,
touch at 09:37:19), and HelixScreen binds its touch device only once at start, so it fell back to the HDMI audio jack
(`event3`) and touch did nothing. `/etc/udev/rules.d/98-helixscreen-touch-restart.rules` (on the Pi only, not in git) runs
`systemctl --no-block try-restart helixscreen.service` when the touchscreen appears; expect one UI blink on a late boot. Manual
fix if it ever recurs: `sudo systemctl restart helixscreen`. Not yet verified across a cold boot. The printer type is left unset for the user to
choose on the first-run wizard. The polkit power-off/reboot rule failed to install, so on-screen Shutdown/Reboot may be refused.

## Stepper buzz results (2026-10-20)

- Z: `stepper_z` = back motor, `stepper_z1` = front right, `stepper_z2` = front left (viewed from the front). Matches `[z_tilt]` `z_positions` order in `custom/probes/zeroclick.cfg`. All three move the bed the same way: (-) toward the toolhead, (+) away. Z directions are correct as configured (z2 has `!z0_dir_pin`).
- XY: with the original pin assignment `G1 X10` went right but `G1 Y10` went forward, so the CoreXY A/B roles were mirrored. dir pins cannot fix that, so the X and Y driver slots are swapped in `custom/mcus/octopus-pro-h723.cfg` (`x_*` = MOTOR 1, `y_*` = MOTOR 0); `hardware.cfg` now uses the aliases and `printer.cfg` no longer sets `dir_pin`. Re-verify `G91` / `G1 X10` (right) and `G1 Y10` (back) after deploying, then sensorless homing.

## Startup failures found on first print attempts (2026-12-08)

- **Preflight fan check** (`custom/macros/preflight.cfg`): `printer.configfile.settings`
  keys are lowercased (`fan_generic aux_fan`), while `printer[...]` objects keep the
  config case. Any lookup in `cfg` built from a config name (`Aux_Fan`) must use `|lower`.
  Without it every `PRINT_START` failed with "configured fan 'Aux_Fan' is unavailable".
  Fixed in `b68cfd1`.
- **Probe-operation return move** (`custom/macros/python/probe_operation.py`): `[z_tilt]`
  `points` are nozzle coordinates (`use_probe_xy_offsets: false`, read from the live
  config), so the front points sit exactly on `stepper_y` `position_min: 2`. The
  `gcode_position` read back after Z-tilt can land a hair under 2.0, so the return `G1`
  failed with "Move out of range: 115.000 2.000 20.000" after the probe was stowed.
  Both XY moves are now clamped to `toolhead.axis_minimum/axis_maximum`. Deduced from the
  live limits and `klippy.log` (Z-tilt converged on retry 5/10, then the return move
  failed); not reproduced under motion. Fixed in `281dbdf`; confirm with a cold start,
  since Z-tilt is the first motion in `PRINT_START`.
- **Gotcha: never pin a commanded point exactly to an axis min/max.** Positions read back
  from `gcode_position` (or computed from offsets) can differ from the commanded value by
  float dust, and Klipper rejects anything outside `position_min`/`position_max` with no
  tolerance. Leave a margin (about 0.5 mm) for probe points, park and dock coordinates, and
  clamp any macro that re-issues a read-back position to `toolhead.axis_minimum/axis_maximum`.
  Open instance: `[z_tilt]` `points` Y=2 sit exactly on `stepper_y` `position_min: 2`
  (`custom/probes/zeroclick.cfg`); the clamp covers `_ZEROCLICK_OPERATION`, but Z-tilt's own
  moves are untouched.
- Moonraker on `tri-zero.local:7125` serves `printer/objects/query` and
  `server/files/logs/klippy.log`, which is enough to check live limits and trace a failure
  without SSH.
