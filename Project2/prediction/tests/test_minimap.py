import copy,json,math,unittest
import numpy as np
from PIL import Image
from Project2.prediction.src import minimap as mm
from Project2.prediction.src.minimap_control import MinimapFollower,MinimapControlConfig
from Project2.prediction.src.road_dashboard import overlay


def asset():
    vertices=np.array([[25,15],[25,45],[45,45],[45,5],[5,5],[5,15],[25,15]],float)
    points=[];ss=[];s=0.
    for a,b in zip(vertices,vertices[1:]):
        length=np.linalg.norm(b-a)
        for v in np.arange(0,length,.25):points.append((a+(b-a)*v/length).tolist());ss.append(s+v)
        s+=length
    return dict(roi=list(mm.ROI),path=points,arc_length=ss,length=s,su_per_pixel=5400.)


def image(x=25,y=18,color='pink'):
    rgb=np.full((160,240,3),[55,155,55],np.uint8)
    x+=mm.ROI[0];y+=mm.ROI[1]
    rgb[y-1:y+3,x-1:x+3]=0
    rgb[y:y+2,x:x+2]=[255,90,99] if color=='pink' else [255,255,255]
    return rgb


MOTION=dict(valid=True,d_lat=0.,d_fwd=0.,d_yaw=0.)


class MinimapTests(unittest.TestCase):
    def test_marker_template_handles_blink_and_rejects_color_without_border(self):
        for color in ('pink','white'):
            r=mm.marker_candidates(image(color=color));self.assertEqual(len(r),1)
            self.assertEqual(r[0]['position'],[25.5,18.5])
        rgb=image();rgb[mm.ROI[1]+17:mm.ROI[1]+21,mm.ROI[0]+24:mm.ROI[0]+28]=[255,90,99]
        self.assertEqual(mm.marker_candidates(rgb),[])

    def test_static_road_thinning_requires_one_closed_unbranched_loop(self):
        mask=np.zeros((30,30),bool);mask[4:26,4:26]=1;mask[8:22,8:22]=0
        path=mm.trace_loop(mask);self.assertGreater(len(path),40)
        mask[0:15,13:16]=1
        with self.assertRaises(ValueError):mm.trace_loop(mask)

    def test_matching_obeys_progress_gate_and_wraps_course_end(self):
        course=mm.CourseMap(asset())
        np.testing.assert_allclose(course.point(2),course.point(course.length+2))
        r=course.match(course.point(60),prior=0,max_advance=10)
        self.assertTrue(r['s']<=10 or r['s']>=course.length-3)

    def test_tracker_updates_from_both_marker_colors_and_motion_only_for_short_gaps(self):
        t=mm.MinimapTracker(mm.CourseMap(asset()))
        a=t.update(image(),100,MOTION);b=t.update(image(y=19,color='white'),104,MOTION)
        self.assertTrue(a['valid'] and b['valid']);self.assertGreater(b['s'],a['s'])
        blank=np.zeros((160,240,3),np.uint8)
        self.assertTrue(t.update(blank,108,MOTION)['valid'])
        t.update(blank,112,MOTION);t.update(blank,116,MOTION)
        self.assertFalse(t.update(blank,120,MOTION)['valid'])

    def test_frame_jump_resets_motion_history(self):
        t=mm.MinimapTracker(mm.CourseMap(asset()));t.update(image(),100,MOTION)
        r=t.update(np.zeros((160,240,3),np.uint8),200,MOTION)
        self.assertFalse(r['valid'])

    def test_unchanged_quantized_marker_does_not_reapply_stale_heading(self):
        t=mm.MinimapTracker(mm.CourseMap(asset()))
        for i in range(4):r=t.update(image(y=18+i),100+4*i,MOTION)
        heading=r['heading'];measurement=t.last_heading_measurement
        turning=dict(MOTION,d_yaw=.05)
        for frame in (116,120,124,128):r=t.update(image(y=21),frame,turning)
        self.assertAlmostEqual(mm.wrap(r['heading']-heading),.2,places=8)
        self.assertEqual(t.last_heading_measurement,measurement)

    def test_preview_is_in_vehicle_frame_and_steering_sign_is_correct(self):
        follower=MinimapFollower(asset(),MinimapControlConfig(local_weight=0))
        p=dict(tracking=dict(motion=MOTION,speed_su_per_frame=500.),visual_offroad=False,rows=[])
        raw=dict(fresh=False,rows=[],e_lat=None,e_head=None,target_offset=None,confidence=0.)
        # On a southbound straight, a marker east/right on the image is left of travel.
        d=follower.control(image(x=27),p,raw,100)
        self.assertGreater(d['u'],0.)
        self.assertTrue(d['minimap']['valid'])
        self.assertGreater(d['minimap']['target_ground'][1],0)
        json.dumps(d,allow_nan=False)

    def test_overlay_is_read_only_and_draws_map_even_without_local_road(self):
        follower=MinimapFollower(asset())
        raw=dict(fresh=False,rows=[],e_lat=None,e_head=None,target_offset=None,confidence=0.)
        d=follower.control(image(),dict(tracking=dict(motion=MOTION),rows=[]),raw,100)
        original=copy.deepcopy(d)
        self.assertEqual(overlay(Image.fromarray(image()),d).size,(720,480))
        self.assertEqual(d,original)

    def test_equivalent_wrapped_bearing_does_not_create_derivative_kick(self):
        follower=MinimapFollower(asset(),MinimapControlConfig(local_weight=0))
        p=dict(tracking=dict(motion=MOTION,speed_su_per_frame=500.),rows=[])
        raw=dict(fresh=False,rows=[],e_lat=None,e_head=None,target_offset=None,confidence=0.)
        d=follower.control(image(),p,raw,100)
        follower.previous_error=d['error']-2*math.pi
        d=follower.control(image(),p,raw,104)
        self.assertAlmostEqual(d['derivative'],0.,places=8)

    def test_lost_marker_and_road_release_all_keys_after_prediction_expires(self):
        follower=MinimapFollower(asset())
        p=dict(tracking=dict(motion=MOTION,speed_su_per_frame=500.),rows=[])
        raw=dict(fresh=False,rows=[],e_lat=None,e_head=None,target_offset=None,confidence=0.)
        follower.control(image(),p,raw,100)
        blank=np.zeros((160,240,3),np.uint8)
        for frame in (104,108,112,116):d=follower.control(blank,p,raw,frame)
        self.assertFalse(d['usable']);self.assertEqual(d['mask'],0)
        self.assertEqual(d['mode'],'minimap_lost')

    def test_target_behind_camera_keeps_map_control_but_never_emits_nan_projection(self):
        follower=MinimapFollower(asset(),MinimapControlConfig(local_weight=0))
        p=dict(tracking=dict(motion=MOTION,speed_su_per_frame=500.),rows=[])
        raw=dict(fresh=False,rows=[],e_lat=None,e_head=None,target_offset=None,confidence=0.)
        follower.control(image(),p,raw,100)
        follower.tracker.heading=-math.pi/2 # Facing away from the southbound route.
        d=follower.control(image(),p,raw,104)
        self.assertLess(d['minimap']['target_ground'][1],0)
        self.assertNotIn('control_target',d['perception'])
        self.assertIsNone(d['perception']['target_row'])
        self.assertTrue(d['usable'])
        json.dumps(d,allow_nan=False)
        overlay(Image.fromarray(image()),d)


if __name__=='__main__':unittest.main()
