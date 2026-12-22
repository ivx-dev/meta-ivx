# One program of IVX talks to the Databroker, and nobody else says what the car does
# (IVX-VEH, VEH-P16). AGL's helper writes made-up start values after every start, a fresh
# Vehicle.Speed of 0 among them, which a consumer would take for a standing car. AGL's CAN
# provider maps a demo car's bus. Both hold tokens that may write every path, and are Python.
RDEPENDS:packagegroup-agl-kuksa-val-databroker:remove = "agl-vss-helper kuksa-can-provider kuksa-can-provider-conf-agl"
