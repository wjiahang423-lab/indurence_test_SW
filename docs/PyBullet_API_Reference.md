# PyBullet API 参考文档

## 目录
1. [简介](#简介)
2. [连接与仿真会话](#连接与仿真会话)
3. [加载场景与模型](#加载场景与模型)
4. [关节与机器人信息控制](#关节与机器人信息控制)
5. [力与扭矩应用](#力与扭矩应用)
6. [碰撞检测与查询](#碰撞检测与查询)
7. [动力学属性修改](#动力学属性修改)
8. [调试器与可视化](#调试器与可视化)
9. [渲染、相机与图像获取](#渲染相机与图像获取)
10. [状态保存与加载](#状态保存与加载)
11. [视觉与材质修改](#视觉与材质修改)
12. [约束与接触](#约束与接触)
13. [工具与辅助包](#工具与辅助包)
14. [常用常量](#常用常量)
15. [典型使用示例](#典型使用示例)
16. [实践建议与常见陷阱](#实践建议与常见陷阱)

---

## 简介

**PyBullet** 是 Bullet 物理引擎的 Python 绑定。它提供了：
- **实时刚体动力学仿真**：碰撞检测、动力学计算、约束求解。
- **机器人动力学与控制**：正/逆运动学、关节控制、传感器仿真。
- **强化学习环境**：pybullet_envs 提供了一批 Gym 兼容环境。
- **可视化与调试**：GUI 渲染、调试绘图、相机/深度图获取。
- **多种模型格式支持**：URDF、SDF、MJCF、OBJ、STL 等。

### 主要特点
- 轻量级、跨平台（Windows、Linux、macOS）。
- 免费开源（Zlib license）。
- 支持软体仿真、约束、马达控制等高级功能。
- 可用于离线批处理（DIRECT 模式）或实时交互（GUI 模式）。

---

## 连接与仿真会话

### p.connect()
**函数签名**
```python
p.connect(connectionMode=p.DIRECT, options="") -> int
```

**参数**
| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| connectionMode | int | p.DIRECT | 连接模式：p.GUI（窗口）、p.DIRECT（无 GUI、服务器模式）、p.UDP、p.TCP 等 |
| options | str | "" | 可选参数字符串（如 "--width=1024 --height=768" 用于 GUI 分辨率） |

**返回值**
- `physicsClientId` (int)：连接的客户端 ID，后续所有调用可用 `physicsClientId=` 指定（默认 0）。

**说明**
- 建立与物理引擎的连接。必须首先调用。
- `p.GUI`：启动可视化窗口，支持实时交互、调试。
- `p.DIRECT`：无 GUI，用于服务器/自动化脚本，性能最优。

**示例**
```python
import pybullet as p
client = p.connect(p.GUI)  # 带窗口
# client = p.connect(p.DIRECT)  # 无 GUI 模式
```

---

### p.disconnect()
**函数签名**
```python
p.disconnect(physicsClientId=0) -> None
```

**参数**
| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| physicsClientId | int | 0 | 要断开的客户端 ID |

**说明**
- 断开连接并释放所有相关资源（物体、约束、纹理等）。
- 程序结束前应调用。

**示例**
```python
p.disconnect()
```

---

### p.resetSimulation()
**函数签名**
```python
p.resetSimulation(physicsClientId=0) -> None
```

**说明**
- 清空当前场景（删除所有物体、约束等），重置仿真环境。
- 重力、时间步等仿真参数不重置，仍保持之前的值。

**示例**
```python
p.resetSimulation()
```

---

### p.setGravity()
**函数签名**
```python
p.setGravity(gravx, gravy, gravz, physicsClientId=0) -> None
```

**参数**
| 参数 | 类型 | 说明 |
|------|------|------|
| gravx, gravy, gravz | float | 重力加速度向量（m/s²）。通常地球重力为 (0, 0, -9.81) |

**示例**
```python
p.setGravity(0, 0, -9.81)
```

---

### p.stepSimulation()
**函数签名**
```python
p.stepSimulation(physicsClientId=0) -> None
```

**说明**
- 显式推进仿真一个时间步（默认 1/240 秒）。
- 在 DIRECT 模式下，必须主动调用。在 GUI + 实时仿真模式下自动调用。
- 通常在仿真循环中调用。

**示例**
```python
for i in range(10000):
    p.stepSimulation()
```

---

### p.setTimeStep()
**函数签名**
```python
p.setTimeStep(timeStep, physicsClientId=0) -> None
```

**参数**
| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| timeStep | float | 1/240 | 仿真时间步长（秒）。越小越精确但越慢 |

**示例**
```python
p.setTimeStep(1/480)  # 提高精度
```

---

### p.setRealTimeSimulation()
**函数签名**
```python
p.setRealTimeSimulation(enableRealTimeSimulation, physicsClientId=0) -> None
```

**参数**
| 参数 | 类型 | 说明 |
|------|------|------|
| enableRealTimeSimulation | bool | 是否启用实时仿真（根据真实时间自动步进） |

**说明**
- 若启用，仿真将尝试跟随真实时间（GUI 模式中常用）。
- 若禁用，需要手动调用 `stepSimulation()` 推进。

**示例**
```python
p.setRealTimeSimulation(1)  # 实时仿真
```

---

### p.getPhysicsEngineParameters()
**函数签名**
```python
p.getPhysicsEngineParameters(physicsClientId=0) -> dict
```

**返回值**
包含当前仿真参数的字典，如 timeStep、重力、链接阻尼、接触参数等。

**示例**
```python
params = p.getPhysicsEngineParameters()
print(params['timeStep'])
```

---

### p.setPhysicsEngineParameter()
**函数签名**
```python
p.setPhysicsEngineParameter(fixedTimeStep=None, numSubSteps=None, numSolverIterations=None, useSplitImpulse=None, splitImpulsePenetrationThreshold=None, contactBreakingThreshold=None, contactERP=None, contactCFM=None, friction=None, frictionERP=None, restitutionVelocityThreshold=None, spatialForceFieldGravityType=None, enableConeFriction=None, deterministicOverlappingPairs=None, allowedCcdPenetration=None, globalCFM=None, physicsClientId=0) -> None
```

**常用参数**
| 参数 | 说明 |
|------|------|
| numSolverIterations | 约束求解迭代次数（越多越精确但越慢，默认 50） |
| contactERP | 接触约束错误恢复参数 |
| contactCFM | 接触约束柔度参数 |
| enableConeFriction | 启用圆锥摩擦模型 |

**说明**
- 微调仿真的物理行为与精度/性能权衡。

---

## 加载场景与模型

### p.loadURDF()
**函数签名**
```python
p.loadURDF(
    fileName,
    basePosition=[0, 0, 0],
    baseOrientation=[0, 0, 0, 1],
    useFixedBase=False,
    globalScaling=1.0,
    physicsClientId=0,
    flags=0,
    **kwargs
) -> int
```

**参数**
| 参数 | 类型 | 说明 |
|------|------|------|
| fileName | str | URDF 文件路径。可使用相对路径（需通过 setAdditionalSearchPath 注册搜索路径） |
| basePosition | list[3] | 基座初始位置 [x, y, z] |
| baseOrientation | list[4] | 基座初始四元数 [x, y, z, w]。可用 `p.getQuaternionFromEuler()` 从欧拉角转换 |
| useFixedBase | bool | 若为 True，基座固定，不受重力和力学影响 |
| globalScaling | float | 全局缩放因子（应用于所有长度） |
| flags | int | 选项标志（如 `p.URDF_USE_INERTIA_FROM_FILE`） |

**返回值**
- `bodyUniqueId` (int)：新加载物体的唯一 ID，用于后续操作。

**说明**
- 最常用的模型加载函数。
- URDF（Unified Robot Description Format）是标准的机器人模型格式。

**示例**
```python
import pybullet as p
import pybullet_data

p.connect(p.GUI)
p.setAdditionalSearchPath(pybullet_data.getDataPath())

# 加载平面
plane = p.loadURDF("plane.urdf")

# 加载机器人（固定基座）
robot = p.loadURDF("kuka_iiwa/model.urdf", useFixedBase=True)

# 加载物体（自由落体）
cube = p.loadURDF("cube_small.urdf", basePosition=[0, 0, 1])
```

---

### p.loadSDF()
**函数签名**
```python
p.loadSDF(fileName, globalScaling=1.0, physicsClientId=0) -> list[int]
```

**参数**
| 参数 | 说明 |
|------|------|
| fileName | SDF（Simulation Description Format）文件路径 |

**返回值**
- 返回列表，包含载入的所有物体的 ID（SDF 可包含多个物体）。

**说明**
- 加载 SDF 格式文件（ROS/Gazebo 常用）。

---

### p.loadMJCF()
**函数签名**
```python
p.loadMJCF(fileName, globalScaling=1.0, flags=0, physicsClientId=0) -> list[int]
```

**说明**
- 加载 MJCF 格式文件（MuJoCo XML 格式）。
- 返回加载的物体 ID 列表。

---

### p.loadSoftBody()
**函数签名**
```python
p.loadSoftBody(
    fileName,
    basePosition=[0, 0, 0],
    baseOrientation=[0, 0, 0, 1],
    mass=1.0,
    collisionMargin=0.04,
    useNeoHookean=False,
    useBending=False,
    useMassSpring=False,
    useFaceContact=False,
    useClusters=False,
    useRigidCore=False,
    useSelfCollision=False,
    frictionCoeff=0.5,
    repulsionStiffness=800,
    maxStress=None,
    sphereRadius=0.0,
    globalScaling=1.0,
    physicsClientId=0
) -> int
```

**说明**
- 加载软体（布料、绳索、软物体）。需要编译时启用软体支持。
- 支持多种物理模型（Neo-Hookean、质量弹簧、弯曲约束等）。
- 返回软体对象的 ID。

---

### p.createCollisionShape()
**函数签名**
```python
p.createCollisionShape(
    shapeType,
    radius=None,
    halfExtents=None,
    height=None,
    fileName=None,
    meshScale=[1, 1, 1],
    planeNormal=[0, 0, 1],
    flags=0,
    collisionFramePosition=[0, 0, 0],
    collisionFrameOrientation=[0, 0, 0, 1],
    physicsClientId=0
) -> int
```

**参数**
| 参数 | 说明 |
|------|------|
| shapeType | 形状类型：`p.GEOM_SPHERE`、`p.GEOM_BOX`、`p.GEOM_CYLINDER`、`p.GEOM_CAPSULE`、`p.GEOM_MESH` 等 |
| radius | 球体/圆柱/胶囊半径 |
| halfExtents | 长方体的半尺寸 [x, y, z]（实际尺寸为 [2x, 2y, 2z]） |
| height | 圆柱/胶囊的高度 |
| fileName | 网格文件路径（.obj、.stl 等，用于 p.GEOM_MESH） |
| meshScale | 网格缩放因子 |

**返回值**
- `collisionShapeId` (int)：碰撞形状的 ID，用于创建多体时的引用。

**说明**
- 创建碰撞几何（用于物理计算）。
- 可与 `createVisualShape()` 配合使用 `createMultiBody()` 创建自定义物体。

**示例**
```python
# 创建球体碰撞形状
col_shape = p.createCollisionShape(p.GEOM_SPHERE, radius=0.5)

# 创建长方体碰撞形状
col_shape = p.createCollisionShape(p.GEOM_BOX, halfExtents=[0.5, 0.5, 0.5])

# 创建网格碰撞形状
col_shape = p.createCollisionShape(p.GEOM_MESH, fileName="model.obj", meshScale=[1, 1, 1])
```

---

### p.createVisualShape()
**函数签名**
```python
p.createVisualShape(
    shapeType,
    radius=None,
    halfExtents=None,
    height=None,
    fileName=None,
    meshScale=[1, 1, 1],
    planeNormal=[0, 0, 1],
    rgbaColor=[1, 1, 1, 1],
    visualFramePosition=[0, 0, 0],
    visualFrameOrientation=[0, 0, 0, 1],
    flags=0,
    physicsClientId=0
) -> int
```

**说明**
- 创建视觉几何（用于渲染显示）。
- 参数类似 `createCollisionShape()`，但包含 `rgbaColor` 用于指定颜色。

**返回值**
- `visualShapeId` (int)

---

### p.createMultiBody()
**函数签名**
```python
p.createMultiBody(
    baseMass,
    baseCollisionShapeIndex=-1,
    baseVisualShapeIndex=-1,
    basePosition=[0, 0, 0],
    baseOrientation=[0, 0, 0, 1],
    baseInertialFramePosition=[0, 0, 0],
    baseInertialFrameOrientation=[0, 0, 0, 1],
    baseLinearVelocity=[0, 0, 0],
    baseAngularVelocity=[0, 0, 0],
    linkMasses=None,
    linkCollisionShapeIndices=None,
    linkVisualShapeIndices=None,
    linkPositions=None,
    linkOrientations=None,
    linkInertialFramePositions=None,
    linkInertialFrameOrientations=None,
    linkParentIndices=None,
    linkJointTypes=None,
    linkJointAxis=None,
    linkJointFramePositions=None,
    linkJointFrameOrientations=None,
    batchPositions=None,
    useMaximalCoordinates=False,
    flags=0,
    physicsClientId=0
) -> int
```

**参数**
| 参数 | 说明 |
|------|------|
| baseMass | 基座质量（0 = 固定不动） |
| baseCollisionShapeIndex | 基座碰撞形状 ID |
| baseVisualShapeIndex | 基座视觉形状 ID |
| basePosition | 初始位置 |
| baseOrientation | 初始四元数 |
| linkMasses | 各链接质量列表 |
| linkCollisionShapeIndices | 各链接碰撞形状 ID 列表 |
| linkVisualShapeIndices | 各链接视觉形状 ID 列表 |
| linkPositions | 各链接相对位置列表 |
| linkOrientations | 各链接相对四元数列表 |
| linkParentIndices | 各链接的父链接索引列表 |
| linkJointTypes | 各关节类型列表 |
| linkJointAxis | 各关节轴向列表 |

**返回值**
- `bodyUniqueId` (int)

**说明**
- 以编程方式创建多链接物体（代替 URDF）。
- 灵活但参数众多，主要用于复杂的动态生成场景。

**示例**
```python
# 创建简单的两连杆机械臂
col_shape = p.createCollisionShape(p.GEOM_CYLINDER, radius=0.1, height=1.0)
vis_shape = p.createVisualShape(p.GEOM_CYLINDER, radius=0.1, height=1.0, rgbaColor=[1, 0, 0, 1])

body = p.createMultiBody(
    baseMass=1.0,
    baseCollisionShapeIndex=col_shape,
    baseVisualShapeIndex=vis_shape,
    basePosition=[0, 0, 1],
    linkMasses=[1.0, 1.0],
    linkCollisionShapeIndices=[col_shape, col_shape],
    linkVisualShapeIndices=[vis_shape, vis_shape],
    linkPositions=[[0, 0, 0.5], [0, 0, 1.0]],
    linkOrientations=[[0, 0, 0, 1], [0, 0, 0, 1]],
    linkParentIndices=[0, 1],
    linkJointTypes=[p.JOINT_REVOLUTE, p.JOINT_REVOLUTE],
    linkJointAxis=[[0, 1, 0], [0, 1, 0]]
)
```

---

### p.removeBody()
**函数签名**
```python
p.removeBody(bodyUniqueId, physicsClientId=0) -> None
```

**说明**
- 从仿真中删除指定物体。

**示例**
```python
p.removeBody(cube)
```

---

## 关节与机器人信息控制

### p.getNumJoints()
**函数签名**
```python
p.getNumJoints(bodyUniqueId, physicsClientId=0) -> int
```

**说明**
- 返回指定物体的关节总数。

**示例**
```python
num_joints = p.getNumJoints(robot)
print(f"机器人有 {num_joints} 个关节")
```

---

### p.getJointInfo()
**函数签名**
```python
p.getJointInfo(bodyUniqueId, jointIndex, physicsClientId=0) -> tuple
```

**返回值** (tuple，11 个元素)
```
(
    jointIndex,              # 关节索引
    jointName,               # 关节名称（字节串）
    jointType,               # 关节类型（p.JOINT_REVOLUTE 等）
    qIndex,                  # 位置坐标索引（-1 if fixed）
    uIndex,                  # 速度坐标索引（-1 if fixed）
    flags,                   # 标志
    jointDamping,            # 阻尼系数
    jointFriction,           # 摩擦系数
    jointLowerLimit,         # 关节下限
    jointUpperLimit,         # 关节上限
    jointMaxForce,           # 最大力/扭矩
    jointMaxVelocity,        # 最大速度
    linkName,                # 相关链接名称（字节串）
    ... (还有其他字段在新版本中)
)
```

**说明**
- 获取关节的详细信息（静态属性）。

**示例**
```python
for j in range(p.getNumJoints(robot)):
    info = p.getJointInfo(robot, j)
    print(f"关节 {j}: {info[1].decode('utf-8')} 类型={info[2]}")
```

---

### p.getJointState()
**函数签名**
```python
p.getJointState(bodyUniqueId, jointIndex, physicsClientId=0) -> tuple
```

**返回值** (tuple，4 个元素)
```
(
    position,           # 关节位置（弧度或米）
    velocity,           # 关节速度
    reactionForces,     # 反作用力（仅部分关节类型有效）
    appliedTorque       # 施加的力矩（上一步）
)
```

**说明**
- 获取关节的动态状态（当前位置/速度等）。

**示例**
```python
pos, vel, forces, torque = p.getJointState(robot, 0)
print(f"关节 0：位置={pos:.3f}，速度={vel:.3f}")
```

---

### p.resetJointState()
**函数签名**
```python
p.resetJointState(
    bodyUniqueId,
    jointIndex,
    targetValue,
    targetVelocity=0.0,
    physicsClientId=0
) -> None
```

**参数**
| 参数 | 说明 |
|------|------|
| targetValue | 关节目标位置 |
| targetVelocity | 关节目标速度 |

**说明**
- 直接设置关节的位置与速度（不经过物理积分，用于初始化）。
- 常用于将机器人重置到特定姿态。

**示例**
```python
# 将所有关节重置到零位置
for j in range(p.getNumJoints(robot)):
    p.resetJointState(robot, j, targetValue=0.0, targetVelocity=0.0)
```

---

### p.setJointMotorControl2()
**函数签名**
```python
p.setJointMotorControl2(
    bodyUniqueId,
    jointIndex,
    controlMode,
    targetPosition=None,
    targetVelocity=None,
    force=None,
    positionGain=0.03,
    velocityGain=1.0,
    maxVelocity=None,
    physicsClientId=0
) -> None
```

**参数**
| 参数 | 类型 | 说明 |
|------|------|------|
| controlMode | int | 控制模式：`p.POSITION_CONTROL`、`p.VELOCITY_CONTROL`、`p.TORQUE_CONTROL` 等 |
| targetPosition | float | 位置控制的目标位置（只在 POSITION_CONTROL 时有效） |
| targetVelocity | float | 速度控制的目标速度或位置控制时的目标速度 |
| force | float | 力/扭矩大小（TORQUE_CONTROL 时为目标扭矩；POSITION/VELOCITY_CONTROL 时为最大力） |
| positionGain | float | 位置环 PID 的 P 增益（默认 0.03） |
| velocityGain | float | 速度环 PID 的 P 增益（默认 1.0） |

**说明**
- **位置控制**（POSITION_CONTROL）：指定目标位置，电机自动计算所需力/扭矩以到达目标。
- **速度控制**（VELOCITY_CONTROL）：指定目标速度，电机保持该速度。
- **力/扭矩控制**（TORQUE_CONTROL）：直接指定施加的力/扭矩，不自动调节。

**示例**
```python
# 位置控制：让关节 0 移动到 π/4 弧度
p.setJointMotorControl2(
    robot, 0,
    p.POSITION_CONTROL,
    targetPosition=3.14159 / 4,
    force=1000
)

# 速度控制：让关节 1 以 1 rad/s 旋转
p.setJointMotorControl2(
    robot, 1,
    p.VELOCITY_CONTROL,
    targetVelocity=1.0,
    force=100
)

# 扭矩控制：施加 10 N·m 扭矩
p.setJointMotorControl2(
    robot, 2,
    p.TORQUE_CONTROL,
    force=10.0
)
```

---

### p.setJointMotorControlArray()
**函数签名**
```python
p.setJointMotorControlArray(
    bodyUniqueId,
    jointIndices,
    controlMode,
    targetPositions=None,
    targetVelocities=None,
    forces=None,
    positionGains=None,
    velocityGains=None,
    physicsClientId=0
) -> None
```

**说明**
- 同时控制多个关节。参数为列表形式。
- 效率比逐个调用 `setJointMotorControl2()` 更高。

**示例**
```python
# 同时设置前 3 个关节的位置
joint_ids = [0, 1, 2]
target_positions = [0.0, 0.5, 1.0]
p.setJointMotorControlArray(
    robot,
    jointIndices=joint_ids,
    controlMode=p.POSITION_CONTROL,
    targetPositions=target_positions,
    forces=[1000] * 3
)
```

---

### p.calculateInverseKinematics()
**函数签名**
```python
p.calculateInverseKinematics(
    bodyUniqueId,
    endEffectorLinkIndex,
    targetPosition,
    targetOrientation=None,
    lowerLimits=None,
    upperLimits=None,
    jointRanges=None,
    restPoses=None,
    jointDamping=None,
    solver=p.IK_DLS,
    maxNumIterations=20,
    residualThreshold=1e-4,
    physicsClientId=0
) -> list
```

**参数**
| 参数 | 说明 |
|------|------|
| endEffectorLinkIndex | 末端执行器（工具）链接的索引 |
| targetPosition | 末端位置目标 [x, y, z] |
| targetOrientation | 末端方向目标四元数 [x, y, z, w]（可选） |
| lowerLimits | 关节下限列表（可选） |
| upperLimits | 关节上限列表（可选） |
| restPoses | null-space 参考位置列表（用于多解选择） |
| jointDamping | 关节阻尼列表（影响 null-space 行为） |
| solver | 求解器类型（`p.IK_DLS` 阻尼最小二乘、`p.IK_SDLS` 选择阻尼等） |
| maxNumIterations | 最大迭代次数 |
| residualThreshold | 残差阈值（越小精度越高） |

**返回值**
- 列表，每个元素是计算出的关节位置。

**说明**
- 求解逆运动学：给定末端目标位置/方向，计算所需的关节角。
- 支持冗余机械臂的 null-space 处理（通过 restPoses 参数）。

**示例**
```python
# 6-DOF 机械臂末端 IK
target_pos = [0.5, 0.2, 0.8]
target_orn = p.getQuaternionFromEuler([0, 0, 0])

# 假设末端执行器是链接 6
joint_poses = p.calculateInverseKinematics(
    robot,
    endEffectorLinkIndex=6,
    targetPosition=target_pos,
    targetOrientation=target_orn,
    lowerLimits=[-3.14] * 6,
    upperLimits=[3.14] * 6,
    maxNumIterations=100
)

# 应用计算结果
for j in range(len(joint_poses)):
    p.setJointMotorControl2(
        robot, j,
        p.POSITION_CONTROL,
        targetPosition=joint_poses[j]
    )
```

---

### p.getJointStateMultiDof()
**函数签名**
```python
p.getJointStateMultiDof(bodyUniqueId, jointIndex, physicsClientId=0) -> tuple
```

**说明**
- 获取多自由度关节（球形或其他）的状态。
- 返回值包含更复杂的状态向量。

---

### p.calculateIKFast()
**函数签名**
```python
p.calculateIKFast(
    bodyUniqueId,
    endEffectorLinkIndex,
    targetPosition,
    targetOrientation=None,
    ...
) -> list
```

**说明**
- 更快的 IK 求解器（基于 KDL/Trac-IK）。
- 可能需要预先生成求解器数据库。

---

## 力与扭矩应用

### p.applyExternalForce()
**函数签名**
```python
p.applyExternalForce(
    objectUniqueId,
    linkIndex,
    forceObj,
    posObj,
    flags=p.WORLD_FRAME,
    physicsClientId=0
) -> None
```

**参数**
| 参数 | 说明 |
|------|------|
| linkIndex | 链接索引（-1 表示基座） |
| forceObj | 力向量 [Fx, Fy, Fz] (N) |
| posObj | 力作用点位置 (m) |
| flags | `p.WORLD_FRAME`（世界坐标）或 `p.LINK_FRAME`（链接本地坐标） |

**说明**
- 施加外力到物体或链接。
- 在当前时间步内有效，下一步会清除。

**示例**
```python
# 在末端执行器位置施加 [10, 0, 0] N 的力
p.applyExternalForce(robot, 6, [10, 0, 0], [0, 0, 0], p.WORLD_FRAME)
```

---

### p.applyExternalTorque()
**函数签名**
```python
p.applyExternalTorque(
    objectUniqueId,
    linkIndex,
    torqueObj,
    flags=p.WORLD_FRAME,
    physicsClientId=0
) -> None
```

**说明**
- 施加外部扭矩。

**示例**
```python
p.applyExternalTorque(robot, 0, [0, 1, 0], p.WORLD_FRAME)
```

---

## 碰撞检测与查询

### p.getContactPoints()
**函数签名**
```python
p.getContactPoints(
    bodyA=-1,
    bodyB=-1,
    linkIndexA=-1,
    linkIndexB=-1,
    physicsClientId=0
) -> list
```

**参数**
| 参数 | 说明 |
|------|------|
| bodyA, bodyB | 物体 ID（-1 表示忽略） |
| linkIndexA, linkIndexB | 链接索引（-1 表示整个物体） |

**返回值**
- 接触点列表，每个元素是一个 tuple：
```
(
    contactFlag,           # 标志
    bodyUniqueIdA,         # 物体 A
    bodyUniqueIdB,         # 物体 B
    linkIndexA,            # 链接 A
    linkIndexB,            # 链接 B
    positionOnAInWF,       # 接触点在 A 的世界位置
    positionOnBInWF,       # 接触点在 B 的世界位置
    contactNormalOnB,      # 接触法向（从 B 指向 A）
    contactDistance,       # 接触距离（负 = 穿透）
    normalForce,           # 法向力大小
    lateralFriction1,      # 摩擦力 1
    lateralFrictionDir1,   # 摩擦方向 1
    lateralFriction2,      # 摩擦力 2
    lateralFrictionDir2    # 摩擦方向 2
)
```

**说明**
- 获取当前所有接触点。
- 可用于碰撞检测、力反馈、接触力分析。

**示例**
```python
contacts = p.getContactPoints(robot, cube)
for c in contacts:
    print(f"接触力: {c[9]} N，位置: {c[5]}")
```

---

### p.getClosestPoints()
**函数签名**
```python
p.getClosestPoints(
    bodyA,
    bodyB,
    distance,
    linkIndexA=-1,
    linkIndexB=-1,
    physicsClientId=0
) -> list
```

**说明**
- 获取两物体在给定距离内的最近点。
- 用于近场碰撞检测或接近警告。

**示例**
```python
closest = p.getClosestPoints(robot, cube, 0.1)
if closest:
    print(f"最小距离: {closest[0][8]} m")
```

---

### p.getAABB()
**函数签名**
```python
p.getAABB(bodyUniqueId, linkIndex=-1, physicsClientId=0) -> tuple
```

**返回值**
- (aabbMin, aabbMax)：轴对齐包围盒的最小和最大角坐标。

**示例**
```python
aabb_min, aabb_max = p.getAABB(robot, 0)
print(f"链接 0 的 AABB: {aabb_min} to {aabb_max}")
```

---

### p.rayTest()
**函数签名**
```python
p.rayTest(rayFromXYZ, rayToXYZ, physicsClientId=0) -> list
```

**参数**
| 参数 | 说明 |
|------|------|
| rayFromXYZ | 射线起点 [x, y, z] |
| rayToXYZ | 射线终点 [x, y, z] |

**返回值**
- 列表，每个元素是 tuple：(objectUniqueId, linkIndex, fraction, position, normal)

**说明**
- 从 rayFrom 到 rayTo 进行单条射线检测。
- 返回第一个击中的物体。

**示例**
```python
# 激光/LiDAR 模拟
hit = p.rayTest([0, 0, 1], [0, 0, 0])
if hit[0] != -1:
    print(f"击中物体 {hit[0]}, 位置 {hit[3]}")
```

---

### p.rayTestBatch()
**函数签名**
```python
p.rayTestBatch(rayFromXYZ, rayToXYZ, physicsClientId=0) -> list
```

**说明**
- 批量射线检测（多条射线同时检测）。
- rayFromXYZ 和 rayToXYZ 都是列表的列表。

**示例**
```python
# 扇形 LiDAR 模拟（32 条射线）
rays_from = [[0, 0, 0]] * 32
rays_to = [
    [0 + 10*np.cos(i*2*np.pi/32), 10*np.sin(i*2*np.pi/32), 0]
    for i in range(32)
]
hits = p.rayTestBatch(rays_from, rays_to)
```

---

## 动力学属性修改

### p.changeDynamics()
**函数签名**
```python
p.changeDynamics(
    bodyUniqueId,
    linkIndex,
    mass=None,
    lateralFriction=None,
    spinning_friction=None,
    rolling_friction=None,
    restitution=None,
    linearDamping=None,
    angularDamping=None,
    frictionAnchor=None,
    ccdSweptSphereRadius=None,
    contactStiffness=None,
    contactDamping=None,
    collisionMargin=None,
    activationState=None,
    maxJointVelocity=None,
    positionLowerLimits=None,
    positionUpperLimits=None,
    physicsClientId=0
) -> None
```

**常用参数**
| 参数 | 说明 |
|------|------|
| mass | 质量（kg）；0 = 固定不动 |
| lateralFriction | 侧向摩擦系数（0 - 1 左右） |
| restitution | 恢复系数（弹性）（0 = 完全非弹性，1 = 完全弹性） |
| linearDamping | 线性阻尼 |
| angularDamping | 角阻尼 |
| contactStiffness | 接触刚度（接触更硬或更软） |
| contactDamping | 接触阻尼 |
| collisionMargin | 碰撞间隙（影响碰撞检测精度） |

**说明**
- 动态修改物体的物理属性（初始化后）。

**示例**
```python
# 增加摩擦
p.changeDynamics(cube, -1, lateralFriction=1.0)

# 增加弹性
p.changeDynamics(ball, -1, restitution=0.8)

# 改变质量
p.changeDynamics(heavy_box, -1, mass=100)
```

---

### p.getDynamicsInfo()
**函数签名**
```python
p.getDynamicsInfo(bodyUniqueId, linkIndex, physicsClientId=0) -> tuple
```

**返回值**
- tuple，包含质量、摩擦、弹性、阻尼等当前动力学属性。

---

## 调试器与可视化

### p.configureDebugVisualizer()
**函数签名**
```python
p.configureDebugVisualizer(flag, enable, physicsClientId=0) -> None
```

**常用 flag**
| flag | 说明 |
|------|------|
| p.COV_ENABLE_GUI | 启用/禁用 GUI 控制面板 |
| p.COV_ENABLE_RENDERING | 启用/禁用渲染（禁用可加速） |
| p.COV_ENABLE_SHADOWS | 启用/禁用阴影 |
| p.COV_ENABLE_SEGMENTATION_MARK_PREVIEW | 显示分割掩码 |
| p.COV_ENABLE_SINGLE_STEP_RENDERING | 单步渲染 |

**示例**
```python
p.configureDebugVisualizer(p.COV_ENABLE_GUI, 0)  # 关闭 GUI 面板
p.configureDebugVisualizer(p.COV_ENABLE_RENDERING, 0)  # 关闭渲染，加速仿真
```

---

### p.resetDebugVisualizerCamera()
**函数签名**
```python
p.resetDebugVisualizerCamera(
    cameraDistance,
    cameraYaw,
    cameraPitch,
    cameraTargetPosition,
    physicsClientId=0
) -> None
```

**参数**
| 参数 | 说明 |
|------|------|
| cameraDistance | 相机到目标的距离（m） |
| cameraYaw | 摄角偏航（度） |
| cameraPitch | 俯仰角（度） |
| cameraTargetPosition | 相机看向的目标 [x, y, z] |

**示例**
```python
p.resetDebugVisualizerCamera(
    cameraDistance=3,
    cameraYaw=45,
    cameraPitch=-30,
    cameraTargetPosition=[0, 0, 0.5]
)
```

---

### p.addUserDebugLine()
**函数签名**
```python
p.addUserDebugLine(
    lineFromXYZ,
    lineToXYZ,
    lineColorRGB=[1, 0, 0],
    lineWidth=1,
    lifeTime=0,
    physicsClientId=0
) -> int
```

**参数**
| 参数 | 说明 |
|------|------|
| lifeTime | 线的存活时间（秒，0 = 永久）。 |

**返回值**
- 调试项目 ID（可用于后续删除）。

**说明**
- 在 3D 场景中绘制调试线（坐标轴、向量、轨迹等）。

**示例**
```python
# 绘制末端执行器的目标位置
target_pos = [0.5, 0.2, 0.8]
p.addUserDebugLine([0, 0, 0], target_pos, [0, 1, 0], lineWidth=3)
```

---

### p.addUserDebugText()
**函数签名**
```python
p.addUserDebugText(
    text,
    textPosition,
    textColorRGB=[1, 1, 1],
    textSize=1.0,
    lifeTime=0,
    physicsClientId=0
) -> int
```

**说明**
- 在 3D 场景中添加文本标签。

**示例**
```python
p.addUserDebugText("Goal", [0.5, 0.2, 1.0], textColorRGB=[1, 1, 0])
```

---

### p.addUserDebugParameter()
**函数签名**
```python
p.addUserDebugParameter(
    paramName,
    rangeMin,
    rangeMax,
    startValue,
    physicsClientId=0
) -> int
```

**返回值**
- 参数 ID。

**说明**
- 在 GUI 中添加可交互的滑块参数。

**示例**
```python
param_id = p.addUserDebugParameter("Target X", -1, 1, 0.0)

# 在仿真循环中读取
for i in range(1000):
    target_x = p.readUserDebugParameter(param_id)
    # 使用 target_x
```

---

### p.readUserDebugParameter()
**函数签名**
```python
p.readUserDebugParameter(debugParameterId, physicsClientId=0) -> float
```

**说明**
- 读取用户通过调试滑块设置的参数值。

---

### p.removeUserDebugItem()
**函数签名**
```python
p.removeUserDebugItem(debugItemUniqueId, physicsClientId=0) -> None
```

**说明**
- 删除调试项（线、文本等）。

---

## 渲染、相机与图像获取

### p.getCameraImage()
**函数签名**
```python
p.getCameraImage(
    width,
    height,
    viewMatrix,
    projectionMatrix,
    shadow=1,
    lightDirection=[1, 1, 1],
    lightColor=[1, 1, 1],
    lightDistance=40,
    renderer=p.ER_TINY_RENDERER,
    flags=0,
    shadow_caster_body_index=-1,
    physicsClientId=0
) -> tuple
```

**参数**
| 参数 | 说明 |
|------|------|
| width, height | 图像分辨率 (像素) |
| viewMatrix | 观察矩阵（使用 p.computeViewMatrix() 计算） |
| projectionMatrix | 投影矩阵（使用 p.computeProjectionMatrixFOV() 计算） |
| renderer | 渲染器类型：`p.ER_TINY_RENDERER`（软渲染，通用）或 `p.ER_BULLET_HARDWARE_OPENGL`（硬件） |
| shadow | 是否启用阴影 |

**返回值**
```
(
    width,                  # 实际图像宽
    height,                 # 实际图像高
    rgbPixels,              # RGB 像素数据
    depthPixels,            # 深度像素数据
    segmentationMaskPixels  # 分割掩码（物体/链接标识）
)
```

**说明**
- 渲染并获取相机图像（RGB、深度、分割）。
- 可用于视觉传感器仿真、强化学习观测等。

**示例**
```python
# 设置相机参数
width, height = 640, 480
view = p.computeViewMatrix(
    cameraEyePosition=[1, 1, 1],
    cameraTargetPosition=[0, 0, 0],
    cameraUpVector=[0, 0, 1]
)
proj = p.computeProjectionMatrixFOV(
    fov=60,
    aspect=width / height,
    nearVal=0.1,
    farVal=100
)

# 获取图像
w, h, rgb, depth, seg = p.getCameraImage(width, height, view, proj)

# 转换为 numpy array
import numpy as np
rgb_array = np.array(rgb).reshape((height, width, 4))
depth_array = np.array(depth).reshape((height, width))
```

---

### p.computeViewMatrix()
**函数签名**
```python
p.computeViewMatrix(
    cameraEyePosition,
    cameraTargetPosition,
    cameraUpVector,
    physicsClientId=0
) -> list
```

**参数**
| 参数 | 说明 |
|------|------|
| cameraEyePosition | 相机位置 [x, y, z] |
| cameraTargetPosition | 相机看向的点 [x, y, z] |
| cameraUpVector | 相机的"上"方向 [x, y, z]（通常 [0, 0, 1]） |

**返回值**
- 16 元素的观察矩阵列表（行优先）。

**示例**
```python
view = p.computeViewMatrix([1, 1, 1], [0, 0, 0], [0, 0, 1])
```

---

### p.computeProjectionMatrixFOV()
**函数签名**
```python
p.computeProjectionMatrixFOV(
    fov,
    aspect,
    nearVal,
    farVal,
    physicsClientId=0
) -> list
```

**参数**
| 参数 | 说明 |
|------|------|
| fov | 视场角（度） |
| aspect | 宽高比（width / height） |
| nearVal | 近剪裁面距离 |
| farVal | 远剪裁面距离 |

**返回值**
- 16 元素的投影矩阵列表。

**示例**
```python
proj = p.computeProjectionMatrixFOV(60, 640/480, 0.1, 100)
```

---

### p.computeProjectionMatrix()
**函数签名**
```python
p.computeProjectionMatrix(
    left, right, bottom, top, nearVal, farVal, physicsClientId=0
) -> list
```

**说明**
- 使用正交投影参数计算投影矩阵（用于正交视图）。

---

## 状态保存与加载

### p.saveState()
**函数签名**
```python
p.saveState(physicsClientId=0) -> int
```

**返回值**
- 状态 ID。

**说明**
- 保存当前仿真状态（物体位置、速度、约束等）到内存。
- 用于快速重置或进行"时光倒流"。

**示例**
```python
state_id = p.saveState()
# ... 仿真一段时间 ...
p.restoreState(state_id)  # 回到保存时的状态
```

---

### p.restoreState()
**函数签名**
```python
p.restoreState(stateUniqueId, physicsClientId=0) -> None
```

**说明**
- 恢复到之前保存的状态。

---

### p.removeState()
**函数签名**
```python
p.removeState(stateUniqueId, physicsClientId=0) -> None
```

**说明**
- 删除保存的状态以释放内存。

---

### p.saveBullet()
**函数签名**
```python
p.saveBullet(fileName, physicsClientId=0) -> None
```

**说明**
- 将整个场景保存到 `.bullet` 文件（Bullet 格式）。
- 可用于长期存储和离线分析。

---

### p.loadBullet()
**函数签名**
```python
p.loadBullet(fileName, physicsClientId=0) -> None
```

**说明**
- 从 `.bullet` 文件加载场景。

---

## 视觉与材质修改

### p.changeVisualShape()
**函数签名**
```python
p.changeVisualShape(
    objectUniqueId,
    linkIndex,
    shapeIndex=-1,
    rgbaColor=None,
    textureUniqueId=-1,
    specularColor=None,
    ambientCoeff=None,
    diffuseCoeff=None,
    specularCoeff=None,
    shininess=None,
    shadowCaster=None,
    flags=None,
    physicsClientId=0
) -> None
```

**参数**
| 参数 | 说明 |
|------|------|
| rgbaColor | RGBA 颜色 [r, g, b, a]（0-1 范围） |
| textureUniqueId | 纹理 ID（从 loadTexture() 获得） |

**示例**
```python
# 改变颜色为红色
p.changeVisualShape(cube, -1, rgbaColor=[1, 0, 0, 1])

# 添加纹理
texture_id = p.loadTexture("brick.png")
p.changeVisualShape(wall, -1, textureUniqueId=texture_id)
```

---

### p.loadTexture()
**函数签名**
```python
p.loadTexture(textureFileName, physicsClientId=0) -> int
```

**返回值**
- 纹理 ID。

**说明**
- 加载纹理文件（.png、.jpg 等）。

---

## 约束与接触

### p.createConstraint()
**函数签名**
```python
p.createConstraint(
    parentBodyUniqueId,
    parentLinkIndex,
    childBodyUniqueId,
    childLinkIndex,
    jointType,
    jointAxis,
    parentFramePosition,
    childFramePosition,
    parentFrameOrientation=[0, 0, 0, 1],
    childFrameOrientation=[0, 0, 0, 1],
    physicsClientId=0
) -> int
```

**参数**
| 参数 | 说明 |
|------|------|
| jointType | 约束类型（`p.JOINT_FIXED`、`p.JOINT_POINT2POINT`、`p.JOINT_HINGE` 等） |
| jointAxis | 关节轴（对某些约束类型） |

**返回值**
- 约束 ID。

**说明**
- 在两个物体/链接之间创建动态约束（如固定、铰链、点对点等）。

**示例**
```python
# 固定约束：将两物体固定在一起
constraint_id = p.createConstraint(
    bodyA, -1,
    bodyB, -1,
    p.JOINT_FIXED,
    [0, 0, 0],
    [0, 0, 0],
    [0, 0, 0]
)
```

---

### p.removeConstraint()
**函数签名**
```python
p.removeConstraint(constraintUniqueId, physicsClientId=0) -> None
```

**说明**
- 删除约束。

---

### p.changeConstraint()
**函数签名**
```python
p.changeConstraint(
    constraintUniqueId,
    pivotInA=None,
    pivotInB=None,
    axisInA=None,
    axisInB=None,
    relativePositionTarget=None,
    relativeOrientationTarget=None,
    erp=None,
    cfm=None,
    maxForce=None,
    collideLinked=None,
    physicsClientId=0
) -> None
```

**说明**
- 修改现有约束的参数。

---

## 工具与辅助包

### pybullet_data
**说明**
- 包含预定义的 URDF、场景文件、纹理等资源的 Python 包。
- 使用前需设置搜索路径。

**示例**
```python
import pybullet as p
import pybullet_data

p.connect(p.GUI)
p.setAdditionalSearchPath(pybullet_data.getDataPath())

# 现在可以直接使用相对路径
plane = p.loadURDF("plane.urdf")
robot = p.loadURDF("r2d2.urdf")
```

### pybullet_envs
**说明**
- Gym 兼容的强化学习环境集合（HalfCheetah、Ant、Walker 等）。

**示例**
```python
import gym
import pybullet_envs

env = gym.make('AntBulletEnv-v0')
obs = env.reset()
for _ in range(1000):
    action = env.action_space.sample()
    obs, reward, done, info = env.step(action)
    env.render()
```

### 矢量/四元数转换函数
```python
p.getQuaternionFromEuler(eulerXYZ) -> quaternion
    # 欧拉角 -> 四元数

p.getEulerFromQuaternion(quaternion) -> eulerXYZ
    # 四元数 -> 欧拉角

p.getMatrixFromQuaternion(quaternion) -> 3x3 matrix
    # 四元数 -> 旋转矩阵

p.getQuaternionFromMatrix(matrix) -> quaternion
    # 旋转矩阵 -> 四元数

p.getPositionAndOrientation(bodyUniqueId) -> (position, orientation)
    # 获取物体的位置和方向

p.resetBasePositionAndOrientation(bodyUniqueId, pos, orn)
    # 重置物体的位置和方向
```

---

## 常用常量

### 连接/渲染模式
```python
p.GUI                           # 带 GUI 窗口的连接
p.DIRECT                        # 无 GUI（直接）连接
p.UDP                           # UDP 网络连接
p.TCP                           # TCP 网络连接
p.SHARED_MEMORY                 # 共享内存（多进程）
```

### 关节类型
```python
p.JOINT_REVOLUTE                # 旋转关节（1 DOF）
p.JOINT_PRISMATIC               # 平移关节（1 DOF）
p.JOINT_SPHERICAL               # 球形关节（3 DOF）
p.JOINT_PLANAR                  # 平面关节
p.JOINT_FIXED                   # 固定关节（0 DOF）
p.JOINT_POINT2POINT             # 点对点约束
```

### 控制模式
```python
p.POSITION_CONTROL              # 位置控制
p.VELOCITY_CONTROL              # 速度控制
p.TORQUE_CONTROL                # 扭矩/力控制
p.PD_CONTROL                    # PD 控制（位置+速度反馈）
```

### 几何体类型
```python
p.GEOM_SPHERE                   # 球体
p.GEOM_BOX                      # 长方体
p.GEOM_CYLINDER                 # 圆柱体
p.GEOM_MESH                     # 网格（从文件加载）
p.GEOM_PLANE                    # 平面
p.GEOM_CAPSULE                  # 胶囊体
p.GEOM_CONE                     # 圆锥
```

### 坐标系标志
```python
p.WORLD_FRAME                   # 世界坐标系
p.LINK_FRAME                    # 链接本地坐标系
```

### 渲染器类型
```python
p.ER_TINY_RENDERER              # 软件渲染（默认，稳定）
p.ER_BULLET_HARDWARE_OPENGL     # 硬件 OpenGL 渲染（可能不可用）
```

### 调试可视化标志
```python
p.COV_ENABLE_GUI                # 启用 GUI 控制面板
p.COV_ENABLE_RENDERING          # 启用渲染
p.COV_ENABLE_SHADOWS            # 启用阴影
p.COV_ENABLE_WIREFRAME          # 启用线框视图
p.COV_ENABLE_VR_TELEPORTING     # 启用 VR 传送
p.COV_ENABLE_SEGMENTATION_MARK_PREVIEW
                                # 显示分割掩码
```

---

## 典型使用示例

### 例 1：基础仿真循环
```python
import pybullet as p
import pybullet_data
import time

# 连接
client = p.connect(p.GUI)
p.setAdditionalSearchPath(pybullet_data.getDataPath())

# 初始化
p.resetSimulation()
p.setGravity(0, 0, -9.81)

# 加载模型
plane = p.loadURDF("plane.urdf")
robot = p.loadURDF("r2d2.urdf", basePosition=[0, 0, 1])

# 仿真循环
for step in range(10000):
    p.stepSimulation()
    time.sleep(1./240.)  # 240 Hz

p.disconnect()
```

---

### 例 2：关节控制与读取
```python
import pybullet as p
import pybullet_data

p.connect(p.GUI)
p.setAdditionalSearchPath(pybullet_data.getDataPath())
p.resetSimulation()
p.setGravity(0, 0, -9.81)

# 加载带关节的机器人
robot = p.loadURDF("kuka_iiwa/model.urdf", useFixedBase=True)

# 遍历关节信息
for j in range(p.getNumJoints(robot)):
    info = p.getJointInfo(robot, j)
    print(f"关节 {j}: {info[1].decode()}, 类型={info[2]}")

# 关节位置控制
target_positions = [0, 0, 0, -1.57, 0, 1.57, 0]
for j, target in enumerate(target_positions[:7]):
    p.setJointMotorControl2(
        robot, j,
        p.POSITION_CONTROL,
        targetPosition=target,
        force=200
    )

# 仿真并读取
for _ in range(1000):
    p.stepSimulation()
    for j in range(min(7, p.getNumJoints(robot))):
        pos, vel, _, _ = p.getJointState(robot, j)
        print(f"j{j}: pos={pos:.3f}, vel={vel:.3f}")

p.disconnect()
```

---

### 例 3：逆运动学
```python
import pybullet as p
import pybullet_data
import numpy as np

p.connect(p.GUI)
p.setAdditionalSearchPath(pybullet_data.getDataPath())
p.resetSimulation()
p.setGravity(0, 0, -9.81)

robot = p.loadURDF("kuka_iiwa/model.urdf", useFixedBase=True)

# 末端执行器链接索引（根据 URDF 确定，通常是最后一个）
ee_link = 6

# 目标位置和方向
target_pos = [0.5, 0.3, 0.8]
target_orn = p.getQuaternionFromEuler([0, 0, 0])

# 求解 IK
joint_angles = p.calculateInverseKinematics(
    robot,
    ee_link,
    target_pos,
    targetOrientation=target_orn,
    maxNumIterations=100,
    residualThreshold=1e-4
)

# 应用到关节
for j in range(min(len(joint_angles), p.getNumJoints(robot))):
    p.setJointMotorControl2(
        robot, j,
        p.POSITION_CONTROL,
        targetPosition=joint_angles[j],
        force=1000
    )

for _ in range(1000):
    p.stepSimulation()

p.disconnect()
```

---

### 例 4：碰撞检测与力反馈
```python
import pybullet as p
import pybullet_data

p.connect(p.GUI)
p.setAdditionalSearchPath(pybullet_data.getDataPath())
p.resetSimulation()
p.setGravity(0, 0, -9.81)

plane = p.loadURDF("plane.urdf")
ball = p.loadURDF("sphere_small.urdf", basePosition=[0, 0, 2])
cube = p.loadURDF("cube_small.urdf", basePosition=[0, 0, 0.5])

for step in range(10000):
    p.stepSimulation()
    
    # 检测碰撞
    contacts = p.getContactPoints(ball, cube)
    if contacts:
        for c in contacts:
            print(f"接触力: {c[9]:.2f} N")
    
    # 检测距离
    closest = p.getClosestPoints(ball, cube, 0.5)
    if closest:
        print(f"最近距离: {closest[0][8]:.3f} m")

p.disconnect()
```

---

### 例 5：相机与图像获取
```python
import pybullet as p
import pybullet_data
import numpy as np
import cv2

p.connect(p.GUI)
p.setAdditionalSearchPath(pybullet_data.getDataPath())
p.resetSimulation()
p.setGravity(0, 0, -9.81)

plane = p.loadURDF("plane.urdf")
robot = p.loadURDF("r2d2.urdf", basePosition=[0, 0, 0.5])

# 相机参数
width, height = 640, 480
fov = 60
aspect = width / height
near = 0.1
far = 100

# 相机位置
eye_pos = [2, 2, 1.5]
target_pos = [0, 0, 0.5]
up_vector = [0, 0, 1]

for step in range(1000):
    p.stepSimulation()
    
    # 计算相机矩阵
    view_matrix = p.computeViewMatrix(eye_pos, target_pos, up_vector)
    proj_matrix = p.computeProjectionMatrixFOV(fov, aspect, near, far)
    
    # 获取图像
    _, _, rgb, depth, seg = p.getCameraImage(
        width, height, view_matrix, proj_matrix,
        renderer=p.ER_TINY_RENDERER
    )
    
    # 转为 numpy 数组
    rgb_array = np.array(rgb).reshape((height, width, 4))
    depth_array = np.array(depth).reshape((height, width))
    
    # 显示（每 10 步）
    if step % 10 == 0:
        cv2.imshow('RGB', rgb_array[:, :, :3])
        cv2.waitKey(1)

cv2.destroyAllWindows()
p.disconnect()
```

---

## 实践建议与常见陷阱

### 性能优化
1. **使用 DIRECT 模式进行批处理**：GUI 会显著降低仿真速度。
   ```python
   p.connect(p.DIRECT)  # 快
   p.connect(p.GUI)     # 慢（对交互友好）
   ```

2. **禁用不必要的渲染**：
   ```python
   p.configureDebugVisualizer(p.COV_ENABLE_RENDERING, 0)  # 加速
   ```

3. **使用数组控制多个关节**：
   ```python
   p.setJointMotorControlArray(...)  # 比逐个调用快
   ```

4. **减少仿真时间步**（但精度降低）：
   ```python
   p.setTimeStep(1/120)  # 减小时间步会加速但失精度
   ```

### 关节索引管理
- 始终用 `p.getNumJoints()` 和 `p.getJointInfo()` 确认关节顺序。
- URDF 中的关节名称与 pybullet 的索引不一定一致。

### 坐标系混淆
- 注意 `WORLD_FRAME` vs `LINK_FRAME`。
- 四元数顺序通常是 [x, y, z, w]（不是 [w, x, y, z]）。

### IK 多解
- 使用 `restPoses` 参数指引求解器选择期望的解：
  ```python
  rest_poses = [0, 0, 0, 0, 0, 0]
  p.calculateInverseKinematics(..., restPoses=rest_poses)
  ```

### 大数据记录
- 避免一次性把所有仿真帧的数据载入内存。
- 使用你工程中的 sqlite 数据库边仿真边存储。

### 物理参数调整
- 不要盲目改 `numSolverIterations` 或 `contactERP`；需要理解其影响。
- 从默认值开始，逐步调整直到满足精度需求。

---

## 更多资源
- 官方 PyBullet 文档：https://pybullet.org/
- GitHub：https://github.com/bulletphysics/bullet3
- 论文与参考：Physics Engines 系列（相关学术资源）

