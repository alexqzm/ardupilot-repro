# Этап 3: пересборка пакетов фермы ROS — выборка jazzy-2026-11-16-n250

Итоги посчитаны `python -m rosrepro.rebuilds` (rosrepro 0.0.2). Прогоны (ветка `ros2-data`, `jazzy-rebuild/`): jazzy-2026-11-16-n250-run47210563918, jazzy-2026-11-16-n250-rerun-run47253213734; итог пакета — из первого прогона, где он собран.

## Итоги

- Пакетов: 250; побитово — 193, только пакет — 0, не совпал — 57, не собран — 0.
- Доля побитово воспроизводимых: 77,2 %, 95-процентный интервал Уилсона 71,6 % … 82,0 %; среди собранных (250) — 77,2 %.
- Стратифицированная оценка доли совпавших пакетов (веса слоёв N_h/N): 77,2 %, 95-процентный интервал 73,5 % … 80,9 % (нормальное приближение с поправкой на конечность слоя).
- С поправкой окружения (проверочные пересборки ниже): 206 из 250, 82,4 %, интервал Уилсона 77,2 % … 86,6 %.
- Две наши сборки: deterministic — 214, hashseed — 35, nondeterministic — 1.
- Окружение ROS восстановлено точно (нет пакетов ROS, собранных позже официального): 231 из 250.
- Исходники: building — 202, gbp — 48.

## По слоям

| Слой | Пакетов | Побитово | Только пакет | Не совпал | Не собран |
|---|---|---|---|---|---|
| compiled | 114 | 106 | 0 | 8 | 0 |
| interfaces | 39 | 6 | 0 | 33 | 0 |
| other | 74 | 62 | 0 | 12 | 0 |
| python | 15 | 15 | 0 | 0 | 0 |
| vendor | 8 | 4 | 0 | 4 | 0 |

Доли совпавших пакетов по слоям (N_h — размер слоя в совокупности):

| Слой | N_h | n_h | Совпало | Доля | Интервал Уилсона |
|---|---|---|---|---|---|
| compiled | 1123 | 114 | 106 | 93,0 % | 86,8 % … 96,4 % |
| interfaces | 386 | 39 | 6 | 15,4 % | 7,2 % … 29,7 % |
| other | 729 | 74 | 62 | 83,8 % | 73,8 % … 90,5 % |
| python | 149 | 15 | 15 | 100,0 % | 79,6 % … 100,0 % |
| vendor | 77 | 8 | 4 | 50,0 % | 21,5 % … 78,5 % |

## Скрытые входы: классы расхождений

Разметка — файл `causes.json` рядом с этим README; пакеты, совпавшие после поправки окружения, отнесены к своему классу.

| Класс | Пакетов | Пакеты | Чем подтверждено |
|---|---|---|---|
| H1-rosidl: генератор кода rosidl: порядок обхода множества зависит от PYTHONHASHSEED | 34 | automotive-navigation-msgs, autoware-adapi-v1-msgs, autoware-internal-planning-msgs, autoware-perception-msgs, cob-msgs, data-tamer-msgs, data-tamer-tools, ds-dbw-msgs, dynamic-tf-publisher, etsi-its-spatem-ts-msgs, fusioncore-ros, grid-map-msgs, kartech-linear-actuator-msgs, leo-msgs, map-msgs, marker-msgs, marti-introspection-msgs, moveit-task-constructor-msgs, mqtt-client-interfaces, nebula-msgs, nmea-msgs, novatel-oem6-msgs, orbbec-camera-msgs, rmf-door-msgs, rmw-dds-common, robot-localization, rosbag2-interfaces, rosbag2-performance-benchmarking-msgs, septentrio-gnss-driver, soccer-model-msgs, statistics-msgs, theora-image-transport, tobas-mission-msgs, twist-mux-msgs | две наши сборки различаются, две с PYTHONHASHSEED=0 совпадают; различаются сгенерированные *__description.c и библиотеки rosidl_generator_c |
| H1-rosidl, вероятно: тот же механизм, не подтверждён | 1 | open-sound-control-msgs | две наши сборки совпали между собой; от официальной отличается только библиотека rosidl_generator_c (Build ID и debuglink) |
| H1-pip: случайное имя временного каталога pip в файлах .pyc | 1 | mvsim | четыре наши сборки, в том числе две с PYTHONHASHSEED=0, различаются; в .pyc записаны разные каталоги pip-target-… |
| H2: сдвиг зависимостей: время файлов-хуков окружения из ament_cmake_core | 13 | ament-download, asio-cmake-module, canboat-vendor, ecl-build, etsi-its-denm-coding, fastrtps-cmake-module, gz-ogre-next-vendor, lanelet2-python, nlohmann-json-schema-validator-vendor, ros-environment, ros-workspace, tinyxml2-vendor, urg-c | различается только время ament_prefix_path.sh и path.sh; пересборка против снимка, где все зависимости ROS собраны раньше официальной сборки (2026-04-13, 2026-06-18, 2026-09-11), совпала побитово |
| H2, без снимка: тот же сдвиг, проверить нечем: подходящего снимка нет | 5 | tobas-dparam-common, tobas-quadprog, tobas-real-common, tobas-string-tools, tobas-wind-model | различаются те же два файла (в официальном пакете 2026-02-23 15:57:35); пакеты собраны 19.10.2026, ближайший снимок — 2026-11-16, а в нём 16 зависимостей собраны позже |
| H3: сборочная машина: -mtune=native | 1 | mrpt-libposes | различается машинный код libmrpt-bayes и libmrpt-poses; MRPT компилирует с -mtune=native (этап 2) |
| H4: время работы фермы в датах изменения файлов | 2 | audio-common, gtsam | gtsam: Pose2.h изменён патчем debian-changes-4.2.0-4noble при распаковке, у официального файла 05:53:19 — на секунду раньше отметки времени сборки, поэтому дата не ограничена (у нас 05:53:20); audio_common: дата в changelog пакета исходников (24.09.2026 07:00) позже его сборки фермой (21.09.2026 00:35:50), и дата debian/copyright из этой сборки попала в пакет; у нас пакет исходников собран заново из тега |

## Пакеты

| Пакет | Слой | Итог | Две сборки | ROS позже | Исходники | Прогон | Различаются |
|---|---|---|---|---|---|---|---|
| ros-jazzy-ament-black | python | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-ament-cmake-cpplint | other | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-ament-pclint | other | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-apex-test-tools | other | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-apriltag-ros | compiled | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-autoware-behavior-velocity-planner-common | compiled | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-autoware-common-msgs | interfaces | побитово | hashseed | 0 | building | 47210563918 | — |
| ros-jazzy-autoware-core | other | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-autoware-core-localization | other | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-autoware-ekf-localizer | compiled | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-autoware-euclidean-cluster-object-detector | compiled | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-autoware-geography-utils | compiled | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-autoware-motion-velocity-planner-common | compiled | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-autoware-perception-objects-converter | compiled | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-autoware-sample-vehicle-description | other | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-autoware-twist2accel | compiled | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-autoware-utils-geometry | compiled | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-behaviortree-cpp | compiled | побитово | deterministic | 0 | gbp | 47210563918 | — |
| ros-jazzy-bondpy | other | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-camera-calibration | python | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-canopen-402-driver | compiled | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-canopen-inventus-driver | compiled | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-cie-sample-application | compiled | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-class-loader | compiled | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-clearpath-config | python | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-coal | compiled | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-color-util | other | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-compass-conversions | compiled | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-crane-plus-control | compiled | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-cras-cpp-common | compiled | побитово | deterministic | 0 | gbp | 47210563918 | — |
| ros-jazzy-cras-lint | other | побитово | deterministic | 0 | gbp | 47210563918 | — |
| ros-jazzy-crazyflie-server-py | other | побитово | deterministic | 0 | building | 47253213734 | — |
| ros-jazzy-cx-config-plugin | compiled | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-cx-tf2-pose-tracker-plugin | compiled | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-demo-nodes-cpp-native | compiled | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-depthai-bridge | compiled | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-depthai-bridge-v3 | compiled | побитово | deterministic | 0 | gbp | 47210563918 | — |
| ros-jazzy-dispatcher | compiled | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-ds-dbw-can | compiled | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-easynav-nav2-bridge | compiled | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-easynav-sensors | compiled | побитово | deterministic | 0 | gbp | 47210563918 | — |
| ros-jazzy-ecl-mpl | other | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-eigenpy | compiled | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-etsi-its-messages | other | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-event-camera-tools | compiled | побитово | deterministic | 0 | gbp | 47210563918 | — |
| ros-jazzy-examples-rclcpp-minimal-action-server | compiled | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-examples-rclcpp-minimal-publisher | compiled | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-examples-rclcpp-minimal-timer | compiled | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-examples-rclpy-executors | other | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-examples-rclpy-minimal-action-client | other | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-examples-tf2-py | other | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-fadecandy-driver | compiled | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-filters | compiled | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-fuse-loss | compiled | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-fuse-models | compiled | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-generate-parameter-library-py | python | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-geometric-shapes | interfaces | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-gmock-vendor | vendor | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-grbl-ros | other | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-grid-map | other | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-grid-map-sdf | other | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-grid-map-visualization | compiled | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-gz-common-vendor | vendor | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-gz-rendering-vendor | vendor | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-gz-transport-vendor | vendor | побитово | deterministic | 0 | gbp | 47210563918 | — |
| ros-jazzy-hardware-interface-testing | compiled | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-husarion-components-description | other | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-iceoryx-introspection | compiled | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-image-transport-plugins | other | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-image-view | compiled | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-intra-process-demo | compiled | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-irobot-create-control | other | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-irobot-create-gz-sim | other | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-irobot-create-gz-toolbox | compiled | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-joint-command-topic-hardware-interface | compiled | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-jsk-data | python | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-kairos | compiled | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-kdl-parser | compiled | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-kinematics-interface-kdl | compiled | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-kuka-external-control-sdk | other | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-kuka-kr-moveit-config | other | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-kuka-rsi-simulator | other | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-laser-proc | compiled | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-launch | python | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-launch-testing-ros | other | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-leo-fw | compiled | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-leo-gz-plugins | compiled | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-libg2o | compiled | побитово | deterministic | 16 | building | 47210563918 | — |
| ros-jazzy-localization-msgs-tools | compiled | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-log-view | compiled | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-magnetometer-pipeline | compiled | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-microstrain-inertial-driver | interfaces | побитово | deterministic | 0 | gbp | 47210563918 | — |
| ros-jazzy-microstrain-inertial-rqt | other | побитово | deterministic | 0 | gbp | 47210563918 | — |
| ros-jazzy-mocap-optitrack | compiled | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-mola-common | other | побитово | deterministic | 0 | gbp | 47210563918 | — |
| ros-jazzy-mola-demos | other | побитово | deterministic | 0 | gbp | 47210563918 | — |
| ros-jazzy-mola-relocalization | compiled | побитово | deterministic | 0 | gbp | 47210563918 | — |
| ros-jazzy-moveit | other | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-moveit-resources-fanuc-moveit-config | other | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-moveit-resources-prbt-moveit-config | other | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-moveit-ros-perception | compiled | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-mp2p-icp | other | побитово | deterministic | 0 | gbp | 47210563918 | — |
| ros-jazzy-mrpt-bayes | compiled | побитово | deterministic | 0 | gbp | 47210563918 | — |
| ros-jazzy-mrpt-comms | compiled | побитово | deterministic | 0 | gbp | 47210563918 | — |
| ros-jazzy-mrpt-math | compiled | побитово | deterministic | 0 | gbp | 47210563918 | — |
| ros-jazzy-mrpt-msgs-bridge | other | побитово | deterministic | 0 | gbp | 47210563918 | — |
| ros-jazzy-mrpt-sensor-gnss-nmea | compiled | побитово | deterministic | 0 | gbp | 47210563918 | — |
| ros-jazzy-mrpt-serialization | compiled | побитово | deterministic | 0 | gbp | 47210563918 | — |
| ros-jazzy-nav2-behavior-tree | compiled | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-nav2-lifecycle-manager | compiled | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-nav2-route | compiled | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-nav2-util | compiled | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-nav2-velocity-smoother | compiled | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-nebula-velodyne-common | compiled | побитово | deterministic | 0 | gbp | 47210563918 | — |
| ros-jazzy-ntrip-client | python | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-open-manipulator-moveit-config | other | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-opennav-docking-bt | compiled | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-pendulum-control | compiled | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-phidgets-digital-inputs | compiled | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-pick-ik | compiled | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-point-cloud-transport-py | compiled | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-pointcloud-conversions | compiled | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-pointcloud-to-laserscan | compiled | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-py-trees | python | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-py-trees-ros-tutorials | python | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-py-trees-ros-viewer | python | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-raspimouse-navigation | other | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-rcl-logging-spdlog | compiled | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-rdl-urdfreader | compiled | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-realsense2-description | other | побитово | deterministic | 0 | gbp | 47210563918 | — |
| ros-jazzy-realtime-tools | compiled | побитово | deterministic | 0 | gbp | 47210563918 | — |
| ros-jazzy-rmf-task | compiled | побитово | deterministic | 0 | gbp | 47210563918 | — |
| ros-jazzy-rmf-visualization-msgs | interfaces | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-rmf-visualization-rviz2-plugins | compiled | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-rmw-implementation-cmake | other | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-robstride-driver | compiled | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-ros-babel-fish | interfaces | побитово | deterministic | 0 | gbp | 47253213734 | — |
| ros-jazzy-ros2-control-test-assets | other | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-ros2-medkit-action-status-bridge | compiled | побитово | deterministic | 0 | gbp | 47210563918 | — |
| ros-jazzy-ros2-medkit-param-beacon | compiled | побитово | deterministic | 0 | gbp | 47210563918 | — |
| ros-jazzy-ros2ai | python | побитово | deterministic | 0 | gbp | 47210563918 | — |
| ros-jazzy-ros2lifecycle | other | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-rosbag2-compression | compiled | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-rosbag2-to-video | python | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-rosbot-hardware-interfaces | compiled | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-rosbridge-suite | other | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-rplidar-ros | compiled | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-rqt-image-overlay | compiled | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-rqt-image-view | compiled | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-rqt-multiplot | interfaces | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-rqt-robot-dashboard | other | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-rqt-tf-tree | other | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-rtest | compiled | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-rviz-2d-overlay-plugins | compiled | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-sick-safevisionary-driver | compiled | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-smach | other | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-so-arm-100-hardware | compiled | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-sophus | other | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-spacenav | compiled | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-spinnaker-camera-driver | compiled | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-swri-geometry-util | compiled | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-system-webview | compiled | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-tf2-eigen-kdl | compiled | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-tile-map | compiled | побитово | deterministic | 0 | gbp | 47210563918 | — |
| ros-jazzy-tobas | other | побитово | deterministic | 0 | gbp | 47210563918 | — |
| ros-jazzy-tobas-core | other | побитово | deterministic | 0 | gbp | 47210563918 | — |
| ros-jazzy-tobas-dummy-pkg | compiled | побитово | deterministic | 0 | gbp | 47210563918 | — |
| ros-jazzy-tobas-dynamixel | other | побитово | deterministic | 0 | gbp | 47210563918 | — |
| ros-jazzy-tobas-kdl-conversions | other | побитово | deterministic | 0 | gbp | 47210563918 | — |
| ros-jazzy-tobas-ssh-client | other | побитово | deterministic | 0 | gbp | 47210563918 | — |
| ros-jazzy-tobas-tile-proxy | python | побитово | deterministic | 0 | gbp | 47253213734 | — |
| ros-jazzy-topic-monitor | other | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-topic-tools | compiled | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-tracetools-analysis | python | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-tracetools-trace | other | побитово | deterministic | 0 | gbp | 47210563918 | — |
| ros-jazzy-turtlebot3-autorace-detect | other | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-turtlebot3-description | other | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-turtlebot3-manipulation-description | other | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-turtlebot3-manipulation-hardware | compiled | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-turtlebot3-manipulation-moveit-config | other | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-turtlebot3-manipulation-navigation2 | other | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-turtlebot3-simulations | other | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-turtlebot4-bringup | other | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-ur-simulation-gz | other | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-ur10-inverse-dynamics-solver | compiled | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-urdf | compiled | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-vision-msgs-rviz-plugins | compiled | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-webots-ros2-driver | compiled | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-webots-ros2-epuck | other | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-wirestead | compiled | побитово | deterministic | 0 | gbp | 47210563918 | — |
| ros-jazzy-xacro | python | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-zed-description | other | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-zenoh-security-tools | compiled | побитово | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-ament-download | other | не совпал | deterministic | 16 | building | 47210563918 | — |
| ros-jazzy-asio-cmake-module | other | не совпал | deterministic | 16 | building | 47210563918 | — |
| ros-jazzy-audio-common | other | не совпал | deterministic | 0 | gbp | 47210563918 | — |
| ros-jazzy-automotive-navigation-msgs | interfaces | не совпал | hashseed | 0 | building | 47210563918 | `./opt/ros/jazzy/include/automotive_navigation_msgs/automotive_navigation_msgs/msg/detail/point_of_interest_response__description.c`, `./opt/ros/jazzy/include/automotive_navigation_msgs/automotive_navigation_msgs/msg/detail/road_network_boundaries__description.c` … |
| ros-jazzy-autoware-adapi-v1-msgs | interfaces | не совпал | hashseed | 0 | building | 47210563918 | `./opt/ros/jazzy/include/autoware_adapi_v1_msgs/autoware_adapi_v1_msgs/msg/detail/diag_graph_status__description.c`, `./opt/ros/jazzy/include/autoware_adapi_v1_msgs/autoware_adapi_v1_msgs/msg/detail/diag_graph_struct__description.c` … |
| ros-jazzy-autoware-internal-planning-msgs | interfaces | не совпал | hashseed | 0 | building | 47210563918 | `./opt/ros/jazzy/include/autoware_internal_planning_msgs/autoware_internal_planning_msgs/msg/detail/candidate_trajectories__description.c`, `./opt/ros/jazzy/include/autoware_internal_planning_msgs/autoware_internal_planning_msgs/msg/detail/candidate_trajectory__description.c` … |
| ros-jazzy-autoware-perception-msgs | interfaces | не совпал | hashseed | 0 | building | 47210563918 | `./opt/ros/jazzy/include/autoware_perception_msgs/autoware_perception_msgs/msg/detail/detected_object__description.c`, `./opt/ros/jazzy/include/autoware_perception_msgs/autoware_perception_msgs/msg/detail/detected_object_kinematics__description.c` … |
| ros-jazzy-canboat-vendor | vendor | не совпал | deterministic | 16 | building | 47210563918 | — |
| ros-jazzy-cob-msgs | interfaces | не совпал | hashseed | 0 | building | 47210563918 | `./opt/ros/jazzy/include/cob_msgs/cob_msgs/msg/detail/dashboard_state__description.c`, `./opt/ros/jazzy/include/cob_msgs/cob_msgs/msg/detail/site_survey__description.c` … |
| ros-jazzy-data-tamer-msgs | interfaces | не совпал | hashseed | 0 | building | 47210563918 | `./opt/ros/jazzy/lib/libdata_tamer_msgs__rosidl_generator_c.so` |
| ros-jazzy-data-tamer-tools | compiled | не совпал | hashseed | 0 | building | 47210563918 | `./opt/ros/jazzy/lib/libdata_tamer_tools__rosidl_generator_c.so` |
| ros-jazzy-ds-dbw-msgs | interfaces | не совпал | hashseed | 0 | building | 47210563918 | `./opt/ros/jazzy/include/ds_dbw_msgs/ds_dbw_msgs/msg/detail/brake_air__description.c`, `./opt/ros/jazzy/include/ds_dbw_msgs/ds_dbw_msgs/msg/detail/brake_info__description.c` … |
| ros-jazzy-dynamic-tf-publisher | interfaces | не совпал | hashseed | 0 | building | 47210563918 | `./opt/ros/jazzy/include/dynamic_tf_publisher/dynamic_tf_publisher/srv/detail/set_dynamic_tf__description.c`, `./opt/ros/jazzy/lib/libdynamic_tf_publisher__rosidl_generator_c.so` |
| ros-jazzy-ecl-build | other | не совпал | deterministic | 16 | building | 47210563918 | — |
| ros-jazzy-etsi-its-denm-coding | compiled | не совпал | deterministic | 16 | building | 47210563918 | — |
| ros-jazzy-etsi-its-spatem-ts-msgs | interfaces | не совпал | hashseed | 0 | building | 47253213734 | `./opt/ros/jazzy/include/etsi_its_spatem_ts_msgs/etsi_its_spatem_ts_msgs/msg/detail/advisory_speed__description.c`, `./opt/ros/jazzy/include/etsi_its_spatem_ts_msgs/etsi_its_spatem_ts_msgs/msg/detail/advisory_speed_list__description.c` … |
| ros-jazzy-fastrtps-cmake-module | other | не совпал | deterministic | 16 | building | 47210563918 | — |
| ros-jazzy-fusioncore-ros | interfaces | не совпал | hashseed | 0 | gbp | 47210563918 | `./opt/ros/jazzy/include/fusioncore_ros/fusioncore_ros/msg/detail/filter_health__description.c`, `./opt/ros/jazzy/include/fusioncore_ros/fusioncore_ros/msg/detail/gnss_status__description.c` … |
| ros-jazzy-grid-map-msgs | compiled | не совпал | hashseed | 0 | building | 47210563918 | `./opt/ros/jazzy/include/grid_map_msgs/grid_map_msgs/msg/detail/grid_map__description.c`, `./opt/ros/jazzy/include/grid_map_msgs/grid_map_msgs/msg/detail/grid_map_info__description.c` … |
| ros-jazzy-gtsam | compiled | не совпал | deterministic | 0 | building | 47210563918 | — |
| ros-jazzy-gz-ogre-next-vendor | vendor | не совпал | deterministic | 17 | building | 47210563918 | — |
| ros-jazzy-kartech-linear-actuator-msgs | interfaces | не совпал | hashseed | 0 | building | 47210563918 | `./opt/ros/jazzy/include/kartech_linear_actuator_msgs/kartech_linear_actuator_msgs/msg/detail/actuator_unique_id_req__description.c`, `./opt/ros/jazzy/include/kartech_linear_actuator_msgs/kartech_linear_actuator_msgs/msg/detail/auto_zero_cal_cmd__description.c` … |
| ros-jazzy-lanelet2-python | compiled | не совпал | deterministic | 1 | building | 47210563918 | — |
| ros-jazzy-leo-msgs | interfaces | не совпал | hashseed | 0 | building | 47210563918 | `./opt/ros/jazzy/lib/libleo_msgs__rosidl_generator_c.so` |
| ros-jazzy-map-msgs | interfaces | не совпал | hashseed | 0 | building | 47210563918 | `./opt/ros/jazzy/include/map_msgs/map_msgs/msg/detail/occupancy_grid_update__description.c`, `./opt/ros/jazzy/include/map_msgs/map_msgs/msg/detail/point_cloud2_update__description.c` … |
| ros-jazzy-marker-msgs | interfaces | не совпал | hashseed | 0 | building | 47210563918 | `./opt/ros/jazzy/include/marker_msgs/marker_msgs/msg/detail/fiducial_detection__description.c`, `./opt/ros/jazzy/include/marker_msgs/marker_msgs/msg/detail/marker__description.c` … |
| ros-jazzy-marti-introspection-msgs | interfaces | не совпал | hashseed | 0 | building | 47210563918 | `./opt/ros/jazzy/include/marti_introspection_msgs/marti_introspection_msgs/msg/detail/node_info__description.c`, `./opt/ros/jazzy/lib/libmarti_introspection_msgs__rosidl_generator_c.so` |
| ros-jazzy-moveit-task-constructor-msgs | interfaces | не совпал | hashseed | 0 | building | 47210563918 | `./opt/ros/jazzy/include/moveit_task_constructor_msgs/moveit_task_constructor_msgs/action/detail/execute_task_solution__description.c`, `./opt/ros/jazzy/include/moveit_task_constructor_msgs/moveit_task_constructor_msgs/msg/detail/solution__description.c` … |
| ros-jazzy-mqtt-client-interfaces | interfaces | не совпал | hashseed | 0 | building | 47210563918 | `./opt/ros/jazzy/lib/libmqtt_client_interfaces__rosidl_generator_c.so` |
| ros-jazzy-mrpt-libposes | other | не совпал | deterministic | 0 | building | 47210563918 | `./opt/ros/jazzy/lib/libmrpt-bayes.so.2.15.21`, `./opt/ros/jazzy/lib/libmrpt-poses.so.2.15.21` |
| ros-jazzy-mvsim | compiled | не совпал | nondeterministic | 0 | gbp | 47210563918 | `./opt/ros/jazzy/lib/python3/dist-packages/mvsim_comms/__pycache__/__init__.cpython-312.pyc`, `./opt/ros/jazzy/lib/python3/dist-packages/mvsim_msgs/__pycache__/AdvertiseServiceRequest_pb2.cpython-312.pyc` … |
| ros-jazzy-nebula-msgs | interfaces | не совпал | hashseed | 0 | gbp | 47210563918 | `./opt/ros/jazzy/include/nebula_msgs/nebula_msgs/msg/detail/nebula_packets__description.c` |
| ros-jazzy-nlohmann-json-schema-validator-vendor | vendor | не совпал | deterministic | 16 | building | 47210563918 | — |
| ros-jazzy-nmea-msgs | interfaces | не совпал | hashseed | 0 | building | 47210563918 | `./opt/ros/jazzy/include/nmea_msgs/nmea_msgs/msg/detail/gpgga__description.c`, `./opt/ros/jazzy/include/nmea_msgs/nmea_msgs/msg/detail/gpgsa__description.c` … |
| ros-jazzy-novatel-oem6-msgs | interfaces | не совпал | hashseed | 0 | gbp | 47210563918 | `./opt/ros/jazzy/lib/libnovatel_oem6_msgs__rosidl_generator_c.so` |
| ros-jazzy-open-sound-control-msgs | interfaces | не совпал | deterministic | 0 | building | 47210563918 | `./opt/ros/jazzy/lib/libopen_sound_control_msgs__rosidl_generator_c.so` |
| ros-jazzy-orbbec-camera-msgs | interfaces | не совпал | hashseed | 0 | building | 47210563918 | `./opt/ros/jazzy/include/orbbec_camera_msgs/orbbec_camera_msgs/msg/detail/depth_filters_status__description.c`, `./opt/ros/jazzy/include/orbbec_camera_msgs/orbbec_camera_msgs/msg/detail/device_info__description.c` … |
| ros-jazzy-rmf-door-msgs | interfaces | не совпал | hashseed | 0 | building | 47210563918 | `./opt/ros/jazzy/include/rmf_door_msgs/rmf_door_msgs/msg/detail/door_request__description.c`, `./opt/ros/jazzy/include/rmf_door_msgs/rmf_door_msgs/msg/detail/door_sessions__description.c` … |
| ros-jazzy-rmw-dds-common | interfaces | не совпал | hashseed | 0 | building | 47210563918 | `./opt/ros/jazzy/lib/librmw_dds_common__rosidl_generator_c.so` |
| ros-jazzy-robot-localization | interfaces | не совпал | hashseed | 0 | building | 47253213734 | `./opt/ros/jazzy/include/robot_localization/robot_localization/srv/detail/from_ll__description.c`, `./opt/ros/jazzy/include/robot_localization/robot_localization/srv/detail/from_ll_array__description.c` … |
| ros-jazzy-ros-environment | other | не совпал | deterministic | 1 | building | 47210563918 | — |
| ros-jazzy-ros-workspace | other | не совпал | deterministic | 1 | building | 47210563918 | — |
| ros-jazzy-rosbag2-interfaces | interfaces | не совпал | hashseed | 0 | building | 47210563918 | `./opt/ros/jazzy/include/rosbag2_interfaces/rosbag2_interfaces/srv/detail/play__description.c`, `./opt/ros/jazzy/lib/librosbag2_interfaces__rosidl_generator_c.so` |
| ros-jazzy-rosbag2-performance-benchmarking-msgs | interfaces | не совпал | hashseed | 0 | building | 47210563918 | `./opt/ros/jazzy/lib/librosbag2_performance_benchmarking_msgs__rosidl_generator_c.so` |
| ros-jazzy-septentrio-gnss-driver | interfaces | не совпал | hashseed | 0 | building | 47210563918 | `./opt/ros/jazzy/include/septentrio_gnss_driver/septentrio_gnss_driver/msg/detail/base_vector_cart__description.c`, `./opt/ros/jazzy/include/septentrio_gnss_driver/septentrio_gnss_driver/msg/detail/meas_epoch__description.c` … |
| ros-jazzy-soccer-model-msgs | interfaces | не совпал | hashseed | 0 | building | 47210563918 | `./opt/ros/jazzy/include/soccer_model_msgs/soccer_model_msgs/msg/detail/ball__description.c`, `./opt/ros/jazzy/include/soccer_model_msgs/soccer_model_msgs/msg/detail/obstacle__description.c` … |
| ros-jazzy-statistics-msgs | interfaces | не совпал | hashseed | 0 | building | 47210563918 | `./opt/ros/jazzy/lib/libstatistics_msgs__rosidl_generator_c.so` |
| ros-jazzy-theora-image-transport | interfaces | не совпал | hashseed | 0 | building | 47210563918 | `./opt/ros/jazzy/include/theora_image_transport/theora_image_transport/msg/detail/packet__description.c` |
| ros-jazzy-tinyxml2-vendor | vendor | не совпал | deterministic | 16 | building | 47210563918 | — |
| ros-jazzy-tobas-dparam-common | other | не совпал | deterministic | 16 | gbp | 47210563918 | — |
| ros-jazzy-tobas-mission-msgs | interfaces | не совпал | hashseed | 0 | gbp | 47210563918 | `./opt/ros/jazzy/include/tobas_mission_msgs/tobas_mission_msgs/action/detail/execute_mission__description.c`, `./opt/ros/jazzy/lib/libtobas_mission_msgs__rosidl_generator_c.so` |
| ros-jazzy-tobas-quadprog | other | не совпал | deterministic | 16 | gbp | 47210563918 | — |
| ros-jazzy-tobas-real-common | other | не совпал | deterministic | 16 | gbp | 47210563918 | — |
| ros-jazzy-tobas-string-tools | compiled | не совпал | deterministic | 16 | gbp | 47210563918 | — |
| ros-jazzy-tobas-wind-model | other | не совпал | deterministic | 16 | gbp | 47210563918 | — |
| ros-jazzy-twist-mux-msgs | interfaces | не совпал | hashseed | 0 | building | 47210563918 | `./opt/ros/jazzy/lib/libtwist_mux_msgs__rosidl_generator_c.so` |
| ros-jazzy-urg-c | compiled | не совпал | deterministic | 16 | building | 47210563918 | — |

## Проверка сдвига зависимостей

| Пакет | Снимок ROS для окружения | ROS позже | Итог | Две сборки |
|---|---|---|---|---|
| ros-jazzy-ament-download | 2026-04-13 | 0 | побитово | deterministic |
| ros-jazzy-asio-cmake-module | 2026-04-13 | 0 | побитово | deterministic |
| ros-jazzy-canboat-vendor | 2026-04-13 | 0 | побитово | deterministic |
| ros-jazzy-ecl-build | 2026-04-13 | 0 | побитово | deterministic |
| ros-jazzy-etsi-its-denm-coding | 2026-09-11 | 0 | побитово | deterministic |
| ros-jazzy-fastrtps-cmake-module | 2026-06-18 | 0 | побитово | deterministic |
| ros-jazzy-gz-ogre-next-vendor | 2026-04-13 | 0 | побитово | deterministic |
| ros-jazzy-lanelet2-python | 2026-09-11 | 0 | побитово | deterministic |
| ros-jazzy-nlohmann-json-schema-validator-vendor | 2026-04-13 | 0 | побитово | deterministic |
| ros-jazzy-ros-environment | 2026-04-13 | 0 | побитово | deterministic |
| ros-jazzy-ros-workspace | 2026-04-13 | 0 | побитово | deterministic |
| ros-jazzy-tinyxml2-vendor | 2026-04-13 | 0 | побитово | deterministic |
| ros-jazzy-urg-c | 2026-04-13 | 0 | побитово | deterministic |
