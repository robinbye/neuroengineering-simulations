# The scene with the puck and the ball, in threepp

The 3D scene on the page [Moving objects as we see them](https://robinbye.github.io/neuroengineering-simulations/air-hockey/)
is drawn with [threepp](https://github.com/markaren/threepp), Lars Ivar Hatledal's C++ library.
The same code becomes two things:

* **The web page.** Emscripten compiles it to WebAssembly, which runs in the browser.
* **A desktop program** with its own window. It shows the scene and the view through the
  observer's eyes, with the same two parts, air hockey and the thrown ball. The figures are only on the page.

| File | What it does |
|---|---|
| `room.hpp`, `room.cpp` | The room, the table, the observer, both arms, the puck, the ball and the machine that throws it |
| `web.cpp` | The functions that the page calls, through `docs/air-hockey/room.js` |
| `desktop.cpp` | The desktop program: time, text, keys and mouse |
| `motion.hpp`, `motion.cpp` | For the desktop program: how the puck and the arm move, and how the puck looks |
| `ball.hpp`, `ball.cpp` | For the desktop program: the ball in the air and the arm that catches it |
| `pictures.hpp`, `pictures.cpp` | For the desktop program: the pictures on the floor and the playing field |

On the page, the geodesics and the movements are in [`docs/air-hockey`](../../docs/air-hockey):
`motion.cpp` is `geometry.js` and `arm.js` in C++, and `ball.cpp` is `flight.js`, `arm3d.js` and
`catch.js`. If you change one, change the other: the Python tests compare them.

threepp changes quickly, so `CMakeLists.txt` names the exact version. To try a newer one, change
`GIT_TAG` there. The first build of either kind downloads threepp and takes several minutes.
Run the commands from the top of the repository.

## Build and run the desktop program

You need a C++20 compiler, CMake, Ninja and, on Linux, the X11 headers. On Manjaro and Arch:

    sudo pacman -S --needed git cmake ninja gcc libx11 libxrandr libxinerama libxcursor libxi

Then:

    cmake -S src/threepp -B build-desktop -G Ninja -DCMAKE_BUILD_TYPE=Release
    cmake --build build-desktop
    ./build-desktop/air-hockey

The keys are listed in the window.

## Build the web page's scene

You only need this after a change to `room.cpp` or `web.cpp`. The result is
`docs/air-hockey/vendor/threepp-room.js`, which is kept in the repository so that the page
works without a build. Install [Emscripten](https://emscripten.org/docs/getting_started/downloads.html)
5.0.6 (the version that threepp itself uses), CMake and Ninja, and run this:

    emcmake cmake -S src/threepp -B build -G Ninja -DCMAKE_BUILD_TYPE=Release
    cmake --build build
    python src/python/figures/web_versions.py

The last line makes browsers fetch the new file.
