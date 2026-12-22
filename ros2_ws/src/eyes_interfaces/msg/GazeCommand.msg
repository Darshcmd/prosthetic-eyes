# Gaze command for both eyes.
# Either set use_fixation_point=true and give a 3D point (vergence for LINKED_STEREO),
# or give per-eye angles in radians (pan + = look left, tilt + = look down).
uint8 LINKED_STEREO=0
uint8 INDEPENDENT=1
uint8 SINGLE=2

std_msgs/Header header
uint8 mode
bool use_fixation_point
geometry_msgs/Point fixation_point     # in header.frame_id (base_link)
float64 left_pan
float64 left_tilt
float64 right_pan
float64 right_tilt
string source                          # e.g. "manual", "person_follow", "ego"
