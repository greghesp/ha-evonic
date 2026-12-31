# Temperature offset

Issue: https://github.com/greghesp/ha-evonic/issues/20
Target: v1.0.2-beta.4

## Why

Some fires misread the room temperature. Today the workaround is to set the
fire higher or lower than you want. Home Assistant should show a corrected
temperature and adjust the target it sends by the same amount.

## Behaviour

`Home Assistant value = fire value + offset`, for both current and target
temperature. Targets are sent as `Home Assistant target - offset`.

| Offset -2 | Fire | Home Assistant |
|---|---|---|
| Current | 22 | 20 |
| Target | 24 | 22 |
| Limits | 11 to 32 | 9 to 30 |

- A "Temperature offset" number appears under Configuration on the device
  page, for fires that have temperature control.
- Whole degrees from -10 to 10, default 0, in the fire's own unit.
- It applies immediately, without reloading, and survives restarts.
- Changing it sends nothing to the fire. The target shown moves instead, so the
  heater can't come on because of the change.
- With an offset of 0, everything behaves as it does now.

## Not included

- Changing what the fire's own app, web page or display shows.
- Fractions of a degree, as the fire only works in whole degrees.
- Converting the offset if the fire is switched between °C and °F. The number
  is kept, so it needs setting again.

## Approaches

1. **Number on the device page (chosen).** Adjustable while comparing with a
   thermometer, and usable in automations. Adds one entity.
2. **Field in the Configure dialog.** No extra entity, but every change reloads
   the integration and automations can't use it.

## How

- Save the offset in the config entry's options, so it is known before the
  climate entity first appears. Restoring it from the number's last state could
  briefly show uncorrected temperatures after a restart and trigger automations.
- The update listener reloads the integration on any saved change. It must skip
  that when only the offset changed.
- The Configure dialog clears saved options when submitted. It must keep them,
  or changing the host would reset the offset.
- Apply the offset in the climate entity only. The device client keeps working
  in the fire's own values.

## Testing

Checks against a simulated fire with Home Assistant 2026.12.4: negative,
positive and zero offsets, limits, both units, nothing sent when the offset
changes, no reload, and the offset surviving a restart and a host change. Then
a check on a real fire.
