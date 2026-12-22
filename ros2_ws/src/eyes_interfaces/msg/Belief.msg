std_msgs/Header header
geometry_msgs/Point[] slots    # slot positions in header.frame_id
ObjectBelief[] objects
bool[] slots_in_view
float32 observation_weight     # 1 = sharp frame, lower = blurred (fast eye motion)
# Exact joint belief for identical hidden objects (cup game): probabilities over all
# placements of n_hidden objects in the slots, in itertools.combinations(range(n_slots),
# n_hidden) order. Empty if not used.
int32 n_hidden
float32[] joint
