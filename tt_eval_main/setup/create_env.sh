#!/usr/bin/env bash
set -euo pipefail

ENV_NAME="${1:-tt-eval-main}"
VLLM_VERSION="${VLLM_VERSION:-0.20.1}"
VLLM_INSTALL_MODE="${VLLM_INSTALL_MODE:-source}"
CUDA_HOME_DIR="${CUDA_HOME_DIR:-/usr/local/cuda}"
CUDA_TOOLKIT_SPEC="${CUDA_TOOLKIT_SPEC:-nvidia::cuda-toolkit=12.8.2}"
CUDA_NVCC_SPEC="${CUDA_NVCC_SPEC:-nvidia::cuda-nvcc=12.8.93}"
TORCH_INDEX_URL="${TORCH_INDEX_URL:-https://download.pytorch.org/whl/cu128}"
TORCH_SPEC="${TORCH_SPEC:-torch==2.11.0+cu128}"
TORCHVISION_SPEC="${TORCHVISION_SPEC:-torchvision==0.26.0+cu128}"
VLLM_SRC_DIR="${VLLM_SRC_DIR:-$HOME/src/vllm-src-${VLLM_VERSION}}"
MAX_JOBS="${MAX_JOBS:-8}"
TORCH_CUDA_ARCH_LIST="${TORCH_CUDA_ARCH_LIST:-9.0}"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

if micromamba env list | awk '{print $1}' | grep -qx "${ENV_NAME}"; then
  echo "Environment ${ENV_NAME} already exists; installing/updating pip packages in it."
else
  micromamba env create -n "${ENV_NAME}" -f "${SCRIPT_DIR}/environment.yml"
fi
micromamba run -n "${ENV_NAME}" python -m pip install -U pip

if [ "${VLLM_INSTALL_MODE}" = "pip" ]; then
  VLLM_SPEC="${VLLM_SPEC:-vllm}"
  micromamba run -n "${ENV_NAME}" python -m pip install "${VLLM_SPEC}" "git+https://github.com/vllm-project/vllm-omni.git"
else
  export CC="${CC:-$(command -v gcc)}"
  export CXX="${CXX:-$(command -v g++)}"
  export MAX_JOBS
  export CMAKE_BUILD_PARALLEL_LEVEL="${CMAKE_BUILD_PARALLEL_LEVEL:-${MAX_JOBS}}"
  export TORCH_CUDA_ARCH_LIST
  export VLLM_TARGET_DEVICE=cuda

  micromamba install -y -n "${ENV_NAME}" -c nvidia -c conda-forge "${CUDA_TOOLKIT_SPEC}" "${CUDA_NVCC_SPEC}"
  ENV_PREFIX="$(micromamba run -n "${ENV_NAME}" python -c 'import os; print(os.environ["CONDA_PREFIX"])')"
  export CUDA_HOME="${ENV_PREFIX}"
  export PATH="${CUDA_HOME}/bin:${ENV_PREFIX}/nvvm/bin:${PATH}"
  export LD_LIBRARY_PATH="${ENV_PREFIX}/lib:${LD_LIBRARY_PATH:-}"

  CUDA_TARGET_DIR="${ENV_PREFIX}/targets/x86_64-linux"
  if [ -x "${CUDA_TARGET_DIR}/bin/nvcc" ] && [ -f "${CUDA_TARGET_DIR}/include/cuda_runtime.h" ]; then
    export CUDA_HOME="${CUDA_TARGET_DIR}"
    export PATH="${CUDA_HOME}/bin:${CUDA_HOME}/nvvm/bin:${ENV_PREFIX}/bin:${ENV_PREFIX}/nvvm/bin:${PATH}"
    export LD_LIBRARY_PATH="${CUDA_HOME}/lib:${CUDA_HOME}/lib64:${LD_LIBRARY_PATH}"
    if [ ! -e "${CUDA_HOME}/bin/crt/link.stub" ] && [ -e "${ENV_PREFIX}/bin/crt/link.stub" ]; then
      ln -sfn "${ENV_PREFIX}/bin/crt" "${CUDA_HOME}/bin/crt"
    fi
  fi

  if [ ! -x "${CUDA_HOME}/bin/nvcc" ] && [ -x "${CUDA_HOME_DIR}/bin/nvcc" ]; then
    export CUDA_HOME="${CUDA_HOME_DIR}"
    export PATH="${CUDA_HOME}/bin:${PATH}"
  fi

  if [ ! -x "${CUDA_HOME}/bin/nvcc" ]; then
    echo "nvcc not found in ${CUDA_HOME}/bin"
    exit 1
  fi
  export CUDAToolkit_ROOT="${CUDA_HOME}"
  export CUDA_TOOLKIT_ROOT_DIR="${CUDA_HOME}"
  export CMAKE_ARGS="${CMAKE_ARGS:-} -DCUDAToolkit_ROOT=${CUDA_HOME} -DCUDA_TOOLKIT_ROOT_DIR=${CUDA_HOME} -DCUDA_INCLUDE_DIRS=${CUDA_HOME}/include"

  micromamba run -n "${ENV_NAME}" python -m pip install -U uv
  micromamba run -n "${ENV_NAME}" python -m pip install "${TORCH_SPEC}" "${TORCHVISION_SPEC}" --index-url "${TORCH_INDEX_URL}"

  mkdir -p "$(dirname "${VLLM_SRC_DIR}")"
  if [ ! -d "${VLLM_SRC_DIR}/.git" ]; then
    rm -rf "${VLLM_SRC_DIR}"
    git clone --branch "v${VLLM_VERSION}" --depth 1 https://github.com/vllm-project/vllm.git "${VLLM_SRC_DIR}"
  fi

  cd "${VLLM_SRC_DIR}"
  BUILD_REQ="requirements/build.txt"
  if [ -f "requirements/build/cuda.txt" ]; then
    BUILD_REQ="requirements/build/cuda.txt"
  fi
  micromamba run -n "${ENV_NAME}" python -m pip install -r "${BUILD_REQ}"
  VLLM_CMAKE_ARGS="-DCUDAToolkit_ROOT=${CUDA_HOME} -DCUDA_TOOLKIT_ROOT_DIR=${CUDA_HOME} -DCUDA_INCLUDE_DIRS=${CUDA_HOME}/include"
  micromamba run -n "${ENV_NAME}" /bin/bash -c "
    set -euo pipefail
    export CUDA_HOME='${CUDA_HOME}'
    export CUDAToolkit_ROOT='${CUDA_HOME}'
    export CUDA_TOOLKIT_ROOT_DIR='${CUDA_HOME}'
    export PATH='${PATH}'
    export LD_LIBRARY_PATH='${LD_LIBRARY_PATH}'
    export CMAKE_ARGS=\"\${CMAKE_ARGS:-} ${VLLM_CMAKE_ARGS}\"
    python -m pip install --no-build-isolation -e .
  "
  micromamba run -n "${ENV_NAME}" python -m pip install "git+https://github.com/vllm-project/vllm-omni.git"
fi
micromamba run -n "${ENV_NAME}" python -m pip show vllm

cat <<EOF
Created micromamba environment: ${ENV_NAME}

Activate it with:
  micromamba activate ${ENV_NAME}
EOF
