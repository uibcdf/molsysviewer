from ...exceptions import ArgumentError


def digest_observation(observation, caller=None):
    if observation is None and caller and caller.endswith(".set_structure_comparison"):
        return None
    if not isinstance(observation, dict):
        raise ArgumentError("observation", value=observation, caller=caller, message="Supply a producer observation.")
    return observation
