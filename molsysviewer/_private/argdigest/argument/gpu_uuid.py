from ...exceptions import ArgumentError


def digest_gpu_uuid(gpu_uuid, caller=None):
    if gpu_uuid is None or isinstance(gpu_uuid, str):
        return gpu_uuid
    raise ArgumentError("gpu_uuid", value=gpu_uuid, caller=caller, message="expected an NVIDIA GPU UUID")
