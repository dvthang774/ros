# Multi-Camera 3D SLAM with RTAB-Map

## 1. Muc tieu

Tai lieu nay mo ta huong chuyen he thong hien tai tu:

- depth image -> `/scan`
- `slam_gmapping`
- map 2D

sang mot pipeline `3D SLAM` dung `RTAB-Map` voi 2 camera RGB-D chay dong thoi.

Muc tieu cua huong nay la tao:

- map 3D tu 2 camera
- map 2D projection cho navigation
- du lieu occupancy/voxel 3D de phuc vu planning cho tay gap

## 2. Dinh nghia ngan gon

`RTAB-Map` la he thong `SLAM` theo huong graph-based, ket hop:

- odometry
- loop closure
- graph optimization
- occupancy grid / point cloud map

Khac voi `octomap_server` chi nhan du lieu da co san de luu occupancy 3D, `RTAB-Map` tu giai bai toan:

- xe dang o dau
- co quay lai vi tri cu hay khong
- du lieu tu nhieu frame co can dong lai hay khong

De roi moi tao ra map 2D / 3D on dinh hon.

## 3. Ket luan nghien cuu

Sau khi doi chieu tai lieu chinh thong cua `rtabmap_ros`, cac diem sau da duoc xac minh:

1. `RTAB-Map` ho tro `multi-RGBD` qua tham so `rgbd_cameras`.
2. Co the dung 2 topic `rgbd_image` dong bo tu 2 node `rgbd_sync`.
3. Neu build `rtabmap_ros` voi `rgbd_cameras > 1`, can bat co build:
   - `RTABMAP_SYNC_MULTI_RGBD=ON`
4. `Grid/3D=true` va `Grid/RayTracing=true` la cap tham so phu hop de bat occupancy map 3D / OctoMap-style ray tracing.

Phan nay duoc xem la `xac minh`.

Phan duoi day la `de xuat tich hop` cho stack Kobuki + 2 camera cua du an nay.

## 4. Hai nguyen tac song con voi 2 camera

### 4.1. Dong bo khong gian

Can khai bao that chinh xac:

- `camera_low` -> `base_link`
- `camera_high` -> `base_link`

Sai lech nho trong TF co the lam:

- ban do 3D bi nhan doi vat the
- loop closure giam chat luong
- point cloud bi lech giua camera tren va camera duoi

### 4.2. Dong bo thoi gian

Khung RGB, Depth va CameraInfo cua moi camera phai duoc sync truoc.

Sau do 2 luong `RGBD` cua 2 camera tiep tuc phai gan thoi gian voi nhau o muc chap nhan duoc.

Neu khong:

- xe dang di se lam cloud bi nhoe
- feature matching mat on dinh
- map 3D bi bong ma

## 5. Kien truc de xuat

Kien truc muc tieu:

```text
camera_high RGB + Depth + CameraInfo
 -> rgbd_sync_high
 -> /rgbd_image_high

camera_low RGB + Depth + CameraInfo
 -> rgbd_sync_low
 -> /rgbd_image_low

/odom
 + TF tree
 + /rgbd_image_high
 + /rgbd_image_low
 -> RTAB-Map
 -> 2D grid
 -> 3D cloud / octomap
```

## 6. Launch file de xuat

File de xuat: `robot/launch/multi_cam_mapping.launch`

```xml
<launch>
  <!-- Camera high -->
  <node pkg="rtabmap_sync" type="rgbd_sync" name="rgbd_sync_high" output="screen">
    <param name="approx_sync" type="bool" value="true"/>
    <remap from="rgb/image" to="/camera_high/rgb/image_raw"/>
    <remap from="depth/image" to="/camera_high/depth/image_raw"/>
    <remap from="rgb/camera_info" to="/camera_high/rgb/camera_info"/>
    <remap from="rgbd_image" to="/rgbd_image_high"/>
  </node>

  <!-- Camera low -->
  <node pkg="rtabmap_sync" type="rgbd_sync" name="rgbd_sync_low" output="screen">
    <param name="approx_sync" type="bool" value="true"/>
    <remap from="rgb/image" to="/camera_low/rgb/image_raw"/>
    <remap from="depth/image" to="/camera_low/depth/image_raw"/>
    <remap from="rgb/camera_info" to="/camera_low/rgb/camera_info"/>
    <remap from="rgbd_image" to="/rgbd_image_low"/>
  </node>

  <!-- RTAB-Map -->
  <node name="rtabmap" pkg="rtabmap_slam" type="rtabmap" output="screen" args="--delete_db_on_start">
    <param name="frame_id" type="string" value="base_link"/>
    <param name="subscribe_rgbd" type="bool" value="true"/>
    <param name="rgbd_cameras" type="int" value="2"/>
    <param name="Grid/3D" type="string" value="true"/>
    <param name="Grid/RayTracing" type="string" value="true"/>
    <param name="Grid/MaxObstacleHeight" type="string" value="2.0"/>

    <remap from="rgbd_image0" to="/rgbd_image_high"/>
    <remap from="rgbd_image1" to="/rgbd_image_low"/>
    <remap from="odom" to="/odom"/>
  </node>
</launch>
```

## 7. Dieu chinh cho du an hien tai

Trong repo nay, camera hien dang o namespace thuc te:

- `/camera_01/...`
- `/camera_02/...`

Vi vay neu anh muon dung 2 camera hien co, launch de xuat can doi ten topic nhu sau:

### Camera tren cao

- `/camera_02/rgb/image_raw`
- `/camera_02/depth/image_rect_raw`
- `/camera_02/rgb/camera_info`

### Camera thap

- `/camera_01/rgb/image_raw`
- `/camera_01/depth/image_rect_raw`
- `/camera_01/rgb/camera_info`

Luu y:

- neu driver thuc te publish `depth/image_raw` thay vi `depth/image_rect_raw`, phai remap theo dung topic song
- neu camera info nam o `depth/camera_info` thay vi `rgb/camera_info`, can kiem tra lai voi `rostopic list`

## 8. Dau ra mong muon

Sau khi RTAB-Map chay on dinh, cac dau ra can uu tien quan tam la:

- `2D grid map`
- `3D occupancy / octomap`
- `3D point cloud`

Trong he sinh thai `rtabmap_ros`, ten topic cu the co the thay doi theo node/launch, nhung ve mat tich hop du an, ta mong doi it nhat:

### Cho navigation

- topic grid 2D de cap cho planner

Muc tieu tich hop:

- thay the hoac bo sung cho `/map`
- cap cho `move_base`

### Cho planning 3D

- topic occupancy 3D / octomap de dua vao `Planning Scene`

Muc tieu tich hop:

- collision object cua mat ban
- collision object cua chan ban
- obstacle 3D cho tay gap

## 9. Loi ich so voi pipeline hien tai

Pipeline hien tai cua repo:

- depth -> `/scan`
- `slam_gmapping`
- map 2D

Uu diem:

- nhe
- de chay tren may yeu
- hop cho teleop va mapping test nhanh

Han che:

- chi co geometry 2D
- khong co cloud 3D chat luong cao
- khong ly tuong cho planning 3D cua tay gap
- kho dung thoi thong tin tu 2 camera trong mot graph SLAM day du

RTAB-Map 2 camera giai quyet tot hon:

- su dung dong thoi 2 goc nhin
- tao point cloud 3D day du hon
- co loop closure
- co occupancy 3D huu ich cho manipulator

## 10. Rui ro tich hop

### 10.1. Tai nguyen tinh toan

2 camera RGB-D + RTAB-Map nang hon ro ret so voi:

- `depthimage_to_laserscan`
- `slam_gmapping`

Can du tru:

- CPU cao hon
- RAM cao hon
- USB bandwidth on dinh

### 10.2. TF sai

Day la rui ro lon nhat.

Neu TF sai:

- point cloud cua 2 camera se lech
- ban do bi bong ma
- loop closure xau

### 10.3. Chuan hoa driver camera

Hien tai he thong da gap xung dot giua:

- `astra.launch`
- `multi_astra2.launch`
- cac node `camera_*_base_link*`

Truoc khi dua RTAB-Map vao, phai lam sach:

- chi giu 1 camera launch chinh
- bo cac static publisher gay TF loop
- xac minh `camera_01` va `camera_02` deu song on dinh

## 11. De xuat lo trinh trien khai

### Phase A

On dinh `multi_astra2.launch`

Pass khi:

- co `/camera_01/...`
- co `/camera_02/...`
- khong con TF loop

### Phase B

Viet launch `multi_cam_mapping.launch` dung `rgbd_sync` + `rtabmap`

Pass khi:

- RTAB-Map nhan duoc ca `rgbd_image_high` va `rgbd_image_low`
- graph khong bi spam loi sync

### Phase C

Xuat map 2D de thay the pipeline `gmapping`

Pass khi:

- Web UI ve duoc map
- navigation dung duoc map do

### Phase D

Xuat cloud 3D / occupancy 3D cho tay gap

Pass khi:

- Planning Scene nhan duoc obstacle 3D
- tay gap co the tranh mat ban khi lap ke hoach

## 12. Quyet dinh kien truc de xuat

Neu muc tieu la:

- chi teleop
- chi map 2D
- uu tien don gian

thi giu pipeline hien tai la hop ly.

Neu muc tieu la:

- 3D SLAM that su
- hop nhat 2 camera cung luc
- phuc vu navigation + manipulator trong cung mot mo hinh khong gian

thi `RTAB-Map` la huong nghien cuu va trien khai uu tien nhat cho repo nay.

## 13. Nguon xac minh

- `rtabmap_ros` README tren GitHub: multi-RGBD build flag va package structure
- Thao luan chinh thuc cua `rtabmap_ros` ve `rgbd_cameras=2` cho RTAB-Map multi-camera
- Tai lieu tham so RTAB-Map tren `docs.ros.org` cho `Grid/3D` va `Grid/RayTracing`

Tai lieu nay la ghi chu kien truc va nghien cuu.
No chua dong nghia rang repo hien tai da tich hop RTAB-Map.
