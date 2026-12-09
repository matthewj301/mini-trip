command = params.get('COMMAND', '')
if command not in ('_Z_TILT_ADJUST_BASE','_BED_MESH_CALIBRATE_BASE','_PROBE_BASE','_PROBE_ACCURACY_BASE','_PROBE_CALIBRATE_BASE'):
    raise_error('ZeroClick: unsupported probe operation')
if printer['toolhead']['homed_axes'] != 'xyz':
    raise_error('ZeroClick: home all axes before probing')
position = printer['gcode_move']['gcode_position']
# gcode_position can read back a hair outside a limit it was commanded exactly onto
# (Z-tilt points sit on Y position_min); clamp every XY return move to the live limits.
lo = printer['toolhead']['axis_minimum']
hi = printer['toolhead']['axis_maximum']
emit('SAVE_GCODE_STATE NAME=_ZEROCLICK_OPERATION')
try:
    emit('DEPLOY_PROBE')
    emit('G90')
    emit('G1 X%s Y%s F6000' % (min(max(position[0], lo[0]), hi[0]), min(max(position[1], lo[1]), hi[1])))
    # Forward parameters individually, excluding our private dispatch selector.
    arguments = ''
    for key, value in params.items():
        if key != 'COMMAND':
            arguments += ' %s=%s' % (key, value)
    if command == '_Z_TILT_ADJUST_BASE' and not arguments:
        # Coarse pass levels the bed; the fine pass then probes from a lower hop. One dock cycle for both.
        tilt = printer['gcode_macro _PRINTER_VARS']
        emit('%s RETRY_TOLERANCE=%s' % (command, tilt['ztilt_coarse_tolerance']))
        emit('%s HORIZONTAL_MOVE_Z=%s' % (command, tilt['ztilt_fine_move_z']))
    else:
        emit(command + arguments)
    # Save the successful operation's result position, not its starting height.
    # In particular PROBE_CALIBRATE has now positioned the nozzle for manual probing.
    result = printer['gcode_move']['gcode_position']
    emit('STOW_PROBE')
    emit('G90')
    emit('G1 X%s Y%s F6000' % (min(max(result[0], lo[0]), hi[0]), min(max(result[1], lo[1]), hi[1])))
    emit('G1 Z%s F600' % result[2])
finally:
    # On a probing error leave the tool/probe where they stopped; no blind docking.
    emit('RESTORE_GCODE_STATE NAME=_ZEROCLICK_OPERATION')
