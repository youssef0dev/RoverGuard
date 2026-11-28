# RoverGuard v0.7 Visual Inspection Agent

## Purpose

RoverGuard v0.7 adds a local perception layer after the robot reaches a room.
The robot captures four labelled views (`FRONT`, `RIGHT`, `REAR`, `LEFT`) and
combines them into one 360-degree overview. A local Ollama vision model analyzes
that overview and returns one constrained JSON finding.

The vision model is advisory. It cannot send wheel velocity, motor PWM,
coordinates, emergency-stop commands, or arbitrary Python calls.

## Safety boundary

```text
English operator command
        |
        v
Text LLM proposes a route
        |
        v
Deterministic mission validator
        |
        v
A* + path follower + safety supervisor
        |
        v
Camera capture at an approved destination
        |
        v
Vision LLM proposes a visual finding
        |
        v
Deterministic visual-finding validator + JSON audit
```

Only the deterministic controller and safety supervisor can produce wheel
commands. The two language-model boundaries are separated from motion control.

## Finding contract

An approved finding contains:

- the configured room name;
- a short summary and visible observations;
- whether an anomaly was detected;
- one bounded anomaly type and severity;
- a confidence value from 0 to 1;
- the labelled views containing evidence;
- one bounded recommendation.

Allowed recommendations are `CONTINUE`, `REINSPECT`, `ALERT_OPERATOR`, and
`RETURN_TO_BASE`. They are recommendations for the operator or mission layer,
not direct motor commands.

A clear report uses exactly `NONE / INFO / CONTINUE`. If a small model reports
an anomaly but contradicts those three policy fields, the deterministic gate
never turns it into a false clear result. It safely canonicalizes the result to
`UNKNOWN / LOW / REINSPECT` and records `policy_adjustments` in the finding.
Unknown fields, invented room names, malformed evidence, and duplicate evidence
views are still rejected.

## Reproducible scenarios

- `normal`: no extra visual evidence is injected.
- `person-down`: a six-part, non-colliding mannequin is placed in the bedroom.

The mannequin is only a simulator test target. It has no medical ground truth,
and RoverGuard must not diagnose a real person. The correct system response is
to preserve evidence and recommend operator review.

## Windows setup

Install the local vision model once:

```powershell
ollama pull qwen3-vl:2b-instruct
```

Start Ollama if it is not already running:

```powershell
Start-Process -FilePath "ollama.exe" -ArgumentList "serve"
```

Run the deterministic anomaly demonstration:

```powershell
python .\run_cognitive_demo.py `
  --map .\world\maps\home_v1.json `
  --command "Go to the bedroom, take a photo, then return to base" `
  --vision-model "qwen3-vl:2b-instruct" `
  --scenario "person-down"
```

The model may classify uncertain evidence as `UNKNOWN` or request `REINSPECT`.
Model perception is probabilistic; the strict validator guarantees contract
consistency, not perfect visual recognition.

## Analyze an existing capture

```powershell
python .\run_visual_inspection.py `
  --room BEDROOM `
  --image .\captures\YOUR_BEDROOM_360_OVERVIEW.png `
  --model "qwen3-vl:2b-instruct"
```

Approved findings are stored under `logs/`. Each audit records the model name,
absolute image path, SHA-256 image hash, validation status, and validated JSON.

## Exit codes

- `0`: navigation and requested visual inspections completed.
- `1`: simulation timeout.
- `2`: robot contact or rejected mission boundary.
- `3`: no safe A* path.
- `4`: navigation completed, but at least one visual inspection failed.

Returning a separate visual failure code prevents an unavailable model or an
invalid response from being reported as a successful inspection.
