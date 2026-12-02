# Codex and Antigravity Orchestration

## Purpose

Use Codex as the technical lead and Google Antigravity as the implementation and verification worker. They are separate agent processes sharing the repository. Coordination must therefore happen through an explicit MCP bridge or, preferably for this project, a repository file contract.

## Recommended Default: File Contract

The default integration is [`AGENT_TASKS.md`](../AGENT_TASKS.md). It is deterministic, reviewable, and does not require a new background service.

## Planning Requests

When the operator asks for a plan and requests a Markdown artifact, use a two-stage process:

1. Codex defines the planning task, constraints, expected evidence, and safety boundary in `AGENT_TASKS.md`.
2. Antigravity researches the repository and implementation alternatives with the highest-capability model available, then writes the proposed plan to the requested Markdown file. Planning-only requests must not modify production code.
3. Codex performs an independent review of the plan, especially ROS topic ownership, TF assumptions, timing, hardware interfaces, failure modes, and rollback.
4. Codex produces the final concise synthesis for the operator and identifies which assumptions require physical validation.

Research from Antigravity is an input, not an approval. Implementation and hardware tests require separate tasks and explicit operator approval.

### Codex responsibilities

- inspect the codebase and define the smallest safe task;
- write the task, acceptance criteria, test commands, and rollback procedure;
- avoid overlapping tasks that edit the same files;
- review the resulting diff and runtime evidence.

### Antigravity responsibilities

- claim one task at a time;
- implement only the declared scope;
- use browser verification for WebUI changes and terminal verification for ROS changes;
- attach evidence and update task status;
- stop and mark the task blocked when hardware access or missing credentials is required.

An Antigravity rule file can point the agent to the contract:

```text
Read AGENT_TASKS.md before changing files. Work only on one unclaimed [ ] task.
Change it to [~] before implementation and [x] only after checks pass.
Never publish directly to robot actuators without an operator-approved test.
```

## MCP Option

MCP is appropriate when a maintained bridge exposes Antigravity actions as explicit tools. The bridge must be verified before use: its command names, authentication, permissions, and failure behavior are not implied by the Antigravity product documentation. Do not install an unreviewed third-party bridge into the production robot environment.

The safe MCP boundary is:

```text
Codex -> MCP coordinator -> Antigravity task/session
                         -> artifact, diff, test result
```

The MCP bridge should expose only narrow operations such as:

- create or claim a task;
- start an implementation session in a selected workspace;
- read task status and artifacts;
- request a review or verification run;
- stop a session.

It should not expose unrestricted shell execution or direct motor/ROS actuator tools.

## Model Routing

Choose the model by task complexity instead of using the strongest model for every step:

| Work | Model class | Reasoning |
|---|---|---|
| Intent extraction and task routing | Fast Gemini/Flash class | Low to medium |
| Normal implementation and browser checks | Gemini Flash or Claude Sonnet | Medium |
| ROS architecture, TF, Nav2, multi-file debugging | Gemini Pro or Claude Sonnet Thinking | High |
| High-risk refactor review | Opus/Carbon class | High |
| Final static/runtime verification | Fast model plus deterministic scripts | Low to medium |

### Required Classification

Codex assigns a level before dispatching a task and uses the higher level when implementation complexity and operational risk differ:

| Level | Examples | Antigravity routing | Codex quality gate |
|---|---|---|---|
| `L1` | Text, CSS, isolated docs | Fast model | Diff and syntax/lint check |
| `L2` | WebUI behavior, API schema, isolated logic | Balanced coding model | Diff, tests, request-flow review |
| `L3` | Multi-file ROS/backend, camera, gesture, follow integration | Advanced reasoning model | Architecture, data-flow, regression, rollback review |
| `L4` | Arm, gripper, teleop arbitration, TF/navigation, deployment | Highest-capability reasoning model | Safety audit, runtime evidence, operator-approved physical test |

Any task that can move the robot or arm is `L4`, even if the code change is small. Antigravity must record the selected level/model in `AGENT_TASKS.md`; Codex independently checks quality before acceptance.

Antigravity's available model list and plan-dependent limits change over time; use its model selector and official model documentation rather than hard-coding a model name in the repository.

## Jupiter Robot Policy

LLMs may produce a structured task, but deterministic ROS nodes must execute the real-time control loop:

```text
User/WebUI
  -> intent router
  -> task coordinator
  -> policy and control lease
  -> ROS adapter/action
  -> feedback verifier
  -> status and AgentMemory
```

Topic ownership is mandatory:

- base teleop: `/cmd_vel_mux/input/teleop`;
- autonomous/task dispatcher: `/cmd_vel_mux/input/navi`;
- arm: `/manipulation_cmd`;
- arm feedback: `/waist_controller/state`, `/shoulder_controller/state`, `/elbow_controller/state`, `/wrist_controller/state`, `/hand_controller/state`.

Before a physical test, verify the node graph with `rosnode info` and `rostopic info`. If an autonomous node publishes to the teleop channel, stop deployment and create a corrective task.

## Completion Evidence

Every completed task must record:

- changed files;
- commands/tests executed;
- browser or ROS evidence;
- deployment status;
- rollback procedure;
- unresolved hardware or network risks.
