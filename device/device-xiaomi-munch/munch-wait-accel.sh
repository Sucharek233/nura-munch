#!/bin/sh
# phosh only looks for an accelerometer at startup. On munch the SLPI sensor
# hub comes up ~35 s after boot, so a quick login leaves phosh without
# auto-rotate. Wait (bounded) until iio-sensor-proxy reports one.
i=0
while [ "$i" -lt 30 ]; do
	busctl --system get-property net.hadess.SensorProxy \
		/net/hadess/SensorProxy net.hadess.SensorProxy \
		HasAccelerometer 2>/dev/null | grep -q true && exit 0
	sleep 1
	i=$((i + 1))
done
exit 0
