# Этап 2: пересборка пакетов фермы ROS — выборка jazzy-2026-11-16-n50

Итоги посчитаны `python -m rosrepro.rebuilds` (rosrepro 0.0.1). Прогоны (ветка `ros2-data`, `jazzy-rebuild/`): jazzy-2026-11-16-n50-run47187593983, jazzy-2026-11-16-n50-gbp-run47197581716, jazzy-2026-11-16-n50-gbp2-run47201324031; итог пакета — из первого прогона, где он собран.

## Итоги

- Пакетов: 50; побитово — 40, только пакет — 0, не совпал — 10, не собран — 0.
- Доля побитово воспроизводимых: 80,0 %, 95-процентный интервал Уилсона 67,0 % … 88,8 %; среди собранных (50) — 80,0 %.
- Две наши сборки: deterministic — 43, hashseed — 7.
- Окружение ROS восстановлено точно (нет пакетов ROS, собранных позже официального): 47 из 50.
- Исходники: building — 43, gbp — 7.

## По слоям

| Слой | Пакетов | Побитово | Только пакет | Не совпал | Не собран |
|---|---|---|---|---|---|
| compiled | 23 | 23 | 0 | 0 | 0 |
| interfaces | 8 | 2 | 0 | 6 | 0 |
| other | 15 | 12 | 0 | 3 | 0 |
| python | 3 | 3 | 0 | 0 | 0 |
| vendor | 1 | 0 | 0 | 1 | 0 |

## Пакеты

| Пакет | Слой | Итог | Две сборки | ROS позже | Исходники | Прогон | Различаются |
|---|---|---|---|---|---|---|---|
| ros-jazzy-ament-pclint | other | побитово | deterministic | 0 | building | 47187593983 | — |
| ros-jazzy-canopen-402-driver | compiled | побитово | deterministic | 0 | building | 47187593983 | — |
| ros-jazzy-canopen-inventus-driver | compiled | побитово | deterministic | 0 | building | 47187593983 | — |
| ros-jazzy-cie-sample-application | compiled | побитово | deterministic | 0 | building | 47187593983 | — |
| ros-jazzy-compass-conversions | compiled | побитово | deterministic | 0 | building | 47187593983 | — |
| ros-jazzy-cx-config-plugin | compiled | побитово | deterministic | 0 | building | 47187593983 | — |
| ros-jazzy-cx-tf2-pose-tracker-plugin | compiled | побитово | deterministic | 0 | building | 47187593983 | — |
| ros-jazzy-ecl-mpl | other | побитово | deterministic | 0 | building | 47187593983 | — |
| ros-jazzy-etsi-its-messages | other | побитово | deterministic | 0 | building | 47187593983 | — |
| ros-jazzy-examples-rclcpp-minimal-timer | compiled | побитово | deterministic | 0 | building | 47187593983 | — |
| ros-jazzy-examples-rclpy-executors | other | побитово | deterministic | 0 | building | 47187593983 | — |
| ros-jazzy-grid-map-sdf | other | побитово | deterministic | 0 | building | 47187593983 | — |
| ros-jazzy-hardware-interface-testing | compiled | побитово | deterministic | 0 | building | 47187593983 | — |
| ros-jazzy-kuka-external-control-sdk | other | побитово | deterministic | 0 | building | 47187593983 | — |
| ros-jazzy-leo-fw | compiled | побитово | deterministic | 0 | building | 47187593983 | — |
| ros-jazzy-log-view | compiled | побитово | deterministic | 0 | building | 47187593983 | — |
| ros-jazzy-magnetometer-pipeline | compiled | побитово | deterministic | 0 | building | 47187593983 | — |
| ros-jazzy-microstrain-inertial-driver | interfaces | побитово | deterministic | 0 | gbp | 47187593983 → 47197581716 | — |
| ros-jazzy-mola-demos | other | побитово | deterministic | 0 | gbp | 47187593983 → 47197581716 | — |
| ros-jazzy-nav2-behavior-tree | compiled | побитово | deterministic | 0 | building | 47187593983 | — |
| ros-jazzy-nav2-lifecycle-manager | compiled | побитово | deterministic | 0 | building | 47187593983 | — |
| ros-jazzy-nav2-util | compiled | побитово | deterministic | 0 | building | 47187593983 | — |
| ros-jazzy-opennav-docking-bt | compiled | побитово | deterministic | 0 | building | 47187593983 | — |
| ros-jazzy-phidgets-digital-inputs | compiled | побитово | deterministic | 0 | building | 47187593983 | — |
| ros-jazzy-pointcloud-to-laserscan | compiled | побитово | deterministic | 0 | building | 47187593983 | — |
| ros-jazzy-ros2ai | python | побитово | deterministic | 0 | gbp | 47187593983 → 47197581716 → 47201324031 | — |
| ros-jazzy-rosbag2-compression | compiled | побитово | deterministic | 0 | building | 47187593983 | — |
| ros-jazzy-rosbag2-to-video | python | побитово | deterministic | 0 | building | 47187593983 | — |
| ros-jazzy-so-arm-100-hardware | compiled | побитово | deterministic | 0 | building | 47187593983 | — |
| ros-jazzy-system-webview | compiled | побитово | deterministic | 0 | building | 47187593983 | — |
| ros-jazzy-theora-image-transport | interfaces | побитово | hashseed | 0 | building | 47187593983 | — |
| ros-jazzy-tobas-dummy-pkg | compiled | побитово | deterministic | 0 | gbp | 47187593983 → 47197581716 | — |
| ros-jazzy-tobas-kdl-conversions | other | побитово | deterministic | 0 | gbp | 47187593983 → 47197581716 | — |
| ros-jazzy-tobas-ssh-client | other | побитово | deterministic | 0 | gbp | 47187593983 → 47197581716 | — |
| ros-jazzy-topic-monitor | other | побитово | deterministic | 0 | building | 47187593983 | — |
| ros-jazzy-tracetools-trace | other | побитово | deterministic | 0 | gbp | 47187593983 → 47197581716 → 47201324031 | — |
| ros-jazzy-ur-simulation-gz | other | побитово | deterministic | 0 | building | 47187593983 | — |
| ros-jazzy-urdf | compiled | побитово | deterministic | 0 | building | 47187593983 | — |
| ros-jazzy-vision-msgs-rviz-plugins | compiled | побитово | deterministic | 0 | building | 47187593983 | — |
| ros-jazzy-xacro | python | побитово | deterministic | 0 | building | 47187593983 | — |
| ros-jazzy-asio-cmake-module | other | не совпал | deterministic | 16 | building | 47187593983 | — |
| ros-jazzy-autoware-perception-msgs | interfaces | не совпал | hashseed | 0 | building | 47187593983 | `./opt/ros/jazzy/include/autoware_perception_msgs/autoware_perception_msgs/msg/detail/detected_object__description.c`, `./opt/ros/jazzy/include/autoware_perception_msgs/autoware_perception_msgs/msg/detail/detected_object_kinematics__description.c` … |
| ros-jazzy-ds-dbw-msgs | interfaces | не совпал | hashseed | 0 | building | 47187593983 | `./opt/ros/jazzy/include/ds_dbw_msgs/ds_dbw_msgs/msg/detail/brake_info__description.c`, `./opt/ros/jazzy/include/ds_dbw_msgs/ds_dbw_msgs/msg/detail/brake_report__description.c` … |
| ros-jazzy-ecl-build | other | не совпал | deterministic | 16 | building | 47187593983 | — |
| ros-jazzy-etsi-its-spatem-ts-msgs | interfaces | не совпал | hashseed | 0 | building | 47187593983 | `./opt/ros/jazzy/include/etsi_its_spatem_ts_msgs/etsi_its_spatem_ts_msgs/msg/detail/advisory_speed__description.c`, `./opt/ros/jazzy/include/etsi_its_spatem_ts_msgs/etsi_its_spatem_ts_msgs/msg/detail/advisory_speed_list__description.c` … |
| ros-jazzy-marker-msgs | interfaces | не совпал | hashseed | 0 | building | 47187593983 | `./opt/ros/jazzy/include/marker_msgs/marker_msgs/msg/detail/fiducial_detection__description.c`, `./opt/ros/jazzy/include/marker_msgs/marker_msgs/msg/detail/marker__description.c` … |
| ros-jazzy-mrpt-libposes | other | не совпал | deterministic | 0 | building | 47187593983 | `./opt/ros/jazzy/lib/libmrpt-bayes.so.2.15.21`, `./opt/ros/jazzy/lib/libmrpt-poses.so.2.15.21` |
| ros-jazzy-rmw-dds-common | interfaces | не совпал | hashseed | 0 | building | 47187593983 | `./opt/ros/jazzy/include/rmw_dds_common/rmw_dds_common/msg/detail/participant_entities_info__description.c`, `./opt/ros/jazzy/lib/librmw_dds_common__rosidl_generator_c.so` |
| ros-jazzy-robot-localization | interfaces | не совпал | hashseed | 0 | building | 47187593983 | `./opt/ros/jazzy/include/robot_localization/robot_localization/srv/detail/from_ll__description.c`, `./opt/ros/jazzy/include/robot_localization/robot_localization/srv/detail/from_ll_array__description.c` … |
| ros-jazzy-tinyxml2-vendor | vendor | не совпал | deterministic | 16 | building | 47187593983 | — |

## Проверка сдвига зависимостей

| Пакет | Снимок ROS для окружения | ROS позже | Итог | Две сборки |
|---|---|---|---|---|
| ros-jazzy-asio-cmake-module | 2026-04-13 | 0 | побитово | deterministic |
| ros-jazzy-ecl-build | 2026-04-13 | 0 | побитово | deterministic |
| ros-jazzy-tinyxml2-vendor | 2026-04-13 | 0 | побитово | deterministic |
