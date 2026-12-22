# One tracked object (cup, ball, person) as seen this step.
string id
string class_name
int32 slot                     # slot index now; -1 = unknown / left the view
int32 prev_slot                # slot index at the previous step; -1 = none
geometry_msgs/Point position   # base_link
geometry_msgs/Vector3 velocity # base_link, m/s
bool visible
bool moving
string container_id            # object it is under ("" if none)
float32 confidence
