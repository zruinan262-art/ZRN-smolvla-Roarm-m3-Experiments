"""M2-011.1 only. Full JPEG and preflight camera geometry are unchanged."""
XYWH=(144,4,1328,1055)
VERSION="m3s.s.front.m2-011.1"

def observation_profile():
    import json,hashlib
    from m3s.camera.roi import RawROI
    from protocol import CFG,_rgb_with_roi
    roi=RawROI((1920,1080),XYWH)
    spec=dict(CFG,schema=VERSION,roi_xywh=list(XYWH))
    digest=hashlib.sha256(json.dumps(spec,sort_keys=True,separators=(',',':')).encode()).hexdigest()
    profile=dict(version=VERSION,xywh=list(XYWH),source_size=[1920,1080],profile=spec,
                 canonical_profile_sha256=digest,rotation=0,color="RGB",source="CAM-001",training_eligible=False)
    return profile,lambda data:_rgb_with_roi(data,roi)
