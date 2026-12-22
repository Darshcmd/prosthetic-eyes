# Categorical belief of one object over the discrete positions (slots).
string object_id
float32[] probabilities        # length = number of slots; sums to 1 (or to the count for identical objects)
string container_id            # container currently covering the object ("" if none/unknown)
float32 entropy_bits
