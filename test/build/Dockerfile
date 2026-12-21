# Modified by Alec Akin (rainmana) for the Veles fork.
FROM ubuntu:24.04

RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
    ca-certificates cmake g++ ninja-build qtbase5-dev libmsgpack-cxx-dev zlib1g-dev \
    libgtest-dev libgmock-dev python3-venv xvfb xauth libgl1-mesa-dri libglx-mesa0 \
    fonts-dejavu-core && rm -rf /var/lib/apt/lists/*

WORKDIR /veles
ENV PATH="/opt/veles/bin:$PATH" LIBGL_ALWAYS_SOFTWARE=1
COPY python/requirements.txt python/
RUN python3 -m venv /opt/veles && python -m pip install -r python/requirements.txt

COPY . .
RUN cmake -S . -B build -G Ninja -DCMAKE_BUILD_TYPE=Release \
    -DVELES_TEST_OPENGL=ON \
    && cmake --build build --parallel 2 --target main_exe run_test render_test \
    && xvfb-run -a ctest --test-dir build --output-on-failure \
    && cmake --install build --prefix /opt/veles \
    && xvfb-run -a python test/build/smoke_desktop.py /opt/veles/bin/veles
