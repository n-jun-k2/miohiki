#!/bin/sh
set -eu

# WSL2ではドライバーが libcuda.so.1 だけを公開することがある。
# Tritonのリンク時には同じライブラリを libcuda.so として参照させる。
if [ -z "${TRITON_LIBCUDA_PATH:-}" ]; then
    cuda_library=$(ldconfig -p | awk '/libcuda\.so\.1 / && !found {print $NF; found=1}')
    if [ -n "$cuda_library" ] && [ ! -e "$(dirname "$cuda_library")/libcuda.so" ]; then
        TRITON_LIBCUDA_PATH=$(mktemp -d)
        ln -s "$cuda_library" "$TRITON_LIBCUDA_PATH/libcuda.so"
        export TRITON_LIBCUDA_PATH
    fi
fi

exec python -m vlm_env.infer_image "$@"
