# Schlepp — Domain Context

## Glossary

**Schleppkurve**
The swept envelope artifact: the boundary polygon traced by a vehicle's body as it executes a maneuver. The primary output of this tool.

**Vehicle**
The kinematic chain being simulated. Consists of a Tractor and an optional Trailer connected at a Hitch Point. A rigid body (car, bus) is the degenerate case with no Trailer.

**Tractor**
The driven, steered segment of the Vehicle. Its geometry is defined by wheelbase, front overhang, rear overhang, and width. The Reference Point lies on the Tractor.

**Trailer**
The towed segment of the Vehicle, connected to the Tractor at the Hitch Point. Defined by the same axle-based geometry as the Tractor. Optional — omitting it gives a rigid-body vehicle.

**Hitch Point**
The articulation point connecting Tractor and Trailer. Located at a fixed offset behind the Tractor's rear axle. The Trailer's front axle center tracks the Hitch Point.

**Reference Point**
The rear axle center of the Tractor. This is the point that traces the Maneuver path. All vehicle kinematics are solved relative to this point.

**Maneuver**
The complete path definition: an ordered list of Path Segments. Fully describes the motion the vehicle executes.

**Path Segment**
One element of a Maneuver. Either a Straight (defined by length in meters) or an Arc (defined by radius in meters and sweep angle in degrees, signed for left/right).

**Swept Envelope**
The union of all Vehicle body rectangles sampled at discrete steps along the Maneuver. Computed via polygon union. Accuracy is controlled by step size (degrees of arc or meters of straight).

**Ghost Position**
A discrete vehicle outline rendered at a sampled position along the Maneuver. Used in SVG output to show the vehicle's progression through the path.
