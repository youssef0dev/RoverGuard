# RoverGuard v0.7

RoverGuard is an autonomous differential-drive inspection robot built as a
simulation-to-real robotics project. It combines PyBullet physics, A* path
planning, odometry, independent collision safety, local-LLM mission planning,
camera actions, telemetry, automated tests, and a hardware-neutral C++ firmware
core.

Version 0.7 adds a **safe local visual-inspection agent**. After reaching an
approved room, RoverGuard can capture a labelled 360-degree overview, analyze it
with a local vision-language model, validate the finding against deterministic
rules, and save a traceable audit without giving the model motor control.

## Highlights

- Wheeled differential-drive robot described in URDF.
- Data-driven PyBullet warehouse and house environments.
- Inflated 2D occupancy grid that accounts for robot footprint and safety margin.
- A* global path planner with path simplification and closed-loop path following.
- Noisy range sensors, filtering, odometry, and localization correction.
- Independent stop/slow/clear safety supervisor with hysteresis.
- Local Ollama mission planner with strict JSON Schema output.
- Deterministic validator that prevents an LLM from controlling motors directly.
- Robot-mounted simulated RGB camera and waypoint-triggered photo capture.
- Local Ollama vision analysis with strict structured findings.
- Deterministic visual policy validation and SHA-256 inspection audits.
- Reproducible normal and person-down mannequin perception scenarios.
- Semantic room aliases in English, French, and Darija Latin.
- CSV telemetry, JSON mission audits, Python tests, and a C++17 firmware/HAL core.

## HomeGuard semantic navigation

The semantic house map is stored at:

```text
world/maps/home_v1.json
```

It defines the physical walls and furniture, room boundaries, safe inspection
points, camera headings, and multilingual room aliases.

Run a deterministic room mission without an LLM:

```powershell
python run_homeguard.py --room cuisine --photo
```

Visit several rooms and return to base:

```powershell
python run_homeguard.py `
  --room salon `
  --room kitchen `
  --room bedroom `
  --photo
```

The command resolves aliases to canonical destinations, for example:

```text
cuisine -> KITCHEN
chambre -> BEDROOM
living room -> SALON
couloir -> CORRIDOR
```

## Local-LLM mission demo

Requirements:

- Ollama running locally;
- installed model `qwen3.5:4b-q4_K_M`.

Plan and validate a home mission without opening PyBullet:

```powershell
python run_cognitive_demo.py `
  --map world/maps/home_v1.json `
  --command "Go to the kitchen and take a photo, inspect the bedroom, then return to base" `
  --plan-only
```

Run the approved mission:

```powershell
python run_cognitive_demo.py `
  --map world/maps/home_v1.json `
  --command "Go to the kitchen and take a photo, inspect the bedroom, then return to base"
```

The LLM can only propose configured destinations, camera actions, and a bounded
speed. A deterministic validator rejects invented rooms, unsafe speeds, repeated
destinations, and photo requests outside the approved route.

## Local visual-inspection demo

Install the vision model once:

```powershell
ollama pull qwen3-vl:2b-instruct
```

Run an end-to-end bedroom inspection with a deterministic mannequin scenario:

```powershell
python run_cognitive_demo.py `
  --map world/maps/home_v1.json `
  --command "Go to the bedroom, take a photo, then return to base" `
  --vision-model "qwen3-vl:2b-instruct" `
  --scenario "person-down"
```

The text model proposes the approved mission. A separate vision model analyzes
the saved 360 overview. A deterministic validator then accepts or rejects the
finding. Neither model can set wheel velocity, motor PWM, coordinates, or the
emergency-stop state.

Analyze a previously saved overview without running the simulator:

```powershell
python run_visual_inspection.py `
  --room BEDROOM `
  --image captures\YOUR_BEDROOM_360_OVERVIEW.png `
  --model "qwen3-vl:2b-instruct"
```

The `person-down` prop is a visual-only simulator mannequin, not a real person
or medical diagnosis. Vision output is probabilistic and may safely return
`UNKNOWN` or `REINSPECT`. See
[docs/VISUAL_INSPECTION_V07.md](docs/VISUAL_INSPECTION_V07.md).

## Warehouse mission demo

The v0.5 multi-point warehouse remains available:

```powershell
python run_cognitive_demo.py `
  --command "Go to P3 and take a photo, then P6, then P8 and take a photo, then return to BASE"
```

Runtime photos are stored under `captures/` and ignored by Git. Telemetry is
stored under `logs/`.

## Installation on Windows

From the repository root, activate the existing virtual environment and install
the dependencies:

```powershell
cd C:\Users\hp\robot-lab\roverguard
& C:\Users\hp\robot-lab\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Supported Python versions: 3.11 through 3.13, 64-bit.

## Tests

The pure software test suite does not require the PyBullet GUI:

```powershell
python -m unittest discover -s tests -v
```

The 49-test suite verifies kinematics, odometry, safety, A*, path following,
camera encoding, AI mission validation, visual schemas and policy validation,
provider boundaries, scenario reproducibility, semantic room parsing, alias
resolution, and reachability between every room.

## Architecture

```text
Operator command
      |
      v
Text LLM -> mission validator -> A* and safety -> wheel commands
                                                |
                                                v
                                      360 camera capture
                                                |
                                                v
Vision LLM -> finding validator -> JSON audit / operator recommendation
```

The LLMs are never allowed to set wheel velocity, motor PWM, coordinates, or
emergency-stop state. Read [docs/AI_ARCHITECTURE.md](docs/AI_ARCHITECTURE.md),
[docs/VISUAL_INSPECTION_V07.md](docs/VISUAL_INSPECTION_V07.md), and
[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for the detailed boundaries.

## Repository structure

```text
roverguard/       Python planning, control, safety, simulation, camera, and AI boundary
robot/            RoverGuard URDF model
world/maps/       Strict JSON warehouse and semantic house maps
tests/            Automated software tests
firmware/         Hardware-neutral C++17 controller and HAL
docs/             Architecture, camera, HomeGuard, and Sim-to-Real documentation
legacy/v0_1/      Early learning scripts preserved for project history
```

## Roadmap

- v0.6: semantic house navigation and room-based inspection.
- v0.7: safe visual anomaly classification with a local vision-language model.
- v0.8: provider adapters, verification actions, and incident reports.
- v1.0: ESP32 hardware abstraction, encoders, real sensors, and Sim-to-Real tests.

## License

MIT License. See [LICENSE](LICENSE).
