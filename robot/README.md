## Robot Layout

- `config/contracts`: command contracts and shared interface definitions.
- `config/mission`: mission runtime parameters.
- `config/navigation`: waypoints and navigation data.
- `launch/bridge`: rosbridge and task dispatcher bringup.
- `launch/mapping`: scan, mapping, localization bringup.
- `launch/mission`: mission pipeline bringup.
- `launch/simulation`: simulator bringup.
- `scripts/bridge`: command/task bridge nodes.
- `scripts/navigation`: navigation adapters.
- `scripts/perception`: perception and object localization.
- `scripts/manipulation`: arm/manipulation adapters.
- `scripts/mission`: orchestration logic.
- `scripts/simulation`: simulator-only drivers and publishers.
- `scripts/operations`: operational start/stop helpers.
- `scripts/diagnostics`: health-check scripts.

Legacy entrypoints are kept in the old locations under `launch/` and `scripts/` as thin wrappers for compatibility.
