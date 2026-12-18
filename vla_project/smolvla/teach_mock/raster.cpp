// 002 只读 CPU 三角形光栅器。输入是仿真位姿和本地 URDF 的三角面，没有相机驱动。
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <vector>
using std::min;
using std::max;

struct Vec {
    double x,y,z;
    Vec operator+(Vec b) const {return {x+b.x,y+b.y,z+b.z};}
    Vec operator-(Vec b) const {return {x-b.x,y-b.y,z-b.z};}
    Vec operator*(double f) const {return {x*f,y*f,z*f};}
    double dot(Vec b) const {return x*b.x+y*b.y+z*b.z;}
    Vec cross(Vec b) const {return {y*b.z-z*b.y,z*b.x-x*b.z,x*b.y-y*b.x};}
    Vec unit() const {return (*this)*(1./std::sqrt(dot(*this)+1e-30));}
};
struct Camera {
    Vec center,eye,right,up;
    double scale;
    int n;
    Vec screen(Vec a) const {
        Vec b=a-center;
        return {n*.5+b.dot(right)*scale,n*.5-b.dot(up)*scale,b.dot(eye)};
    }
};

static uint8_t channel(double c) {return (uint8_t)min(255.,max(0.,c+.5));}
static uint32_t random32(uint32_t& a) {
    a^=a<<13; a^=a>>17; a^=a<<5;
    return a;
}
static void fill(const Vec (&p)[3],int n,const Vec &color, uint8_t* out,float* depth,uint8_t *shadow) {
    double ax=p[1].x-p[0].x,bx=p[2].x-p[0].x;
    double ay=p[1].y-p[0].y,by=p[2].y-p[0].y;
    double den=ax*by-bx*ay;
    if(std::abs(den)<1e-9) return;
    int x0=max(0,(int)std::ceil(min({p[0].x,p[1].x,p[2].x})));
    int x1=min(n-1,(int)std::floor(max({p[0].x,p[1].x,p[2].x})));
    int y0=max(0,(int)std::ceil(min({p[0].y,p[1].y,p[2].y})));
    int y1=min(n-1,(int)std::floor(max({p[0].y,p[1].y,p[2].y})));
    if(x0>x1||y0>y1) return;
    double du=by/den, dv=-ay/den;
    for(int y=y0;y<=y1;y++) {
        double u=((x0-p[0].x)*by-(y-p[0].y)*bx)/den;
        double v=(-(x0-p[0].x)*ay+(y-p[0].y)*ax)/den;
        for(int x=x0;x<=x1;++x,u+=du,v+=dv) {
            if(u< -1e-8||v< -1e-8||u+v>1.00000001) continue;
            int i=y*n+x;
            if(shadow){shadow[i]=255;continue;}
            float z=p[0].z+u*(p[1].z-p[0].z)+v*(p[2].z-p[0].z);
            if(z<depth[i]) continue;
            depth[i]=z;
            out[i*3]=channel(color.x);out[i*3+1]=channel(color.y);out[i*3+2]=channel(color.z);
        }
    }
}

extern "C" void draw(int n, uint8_t* out, uint8_t* mask, uint8_t* shade,
                     const double* cam, const float* mesh, int triangles,
                     const double* transforms, const double* palette, uint32_t seed) {
    Camera view;
    view.n=n; view.center={cam[0],cam[1],cam[2]};
    view.eye=Vec{cam[3],cam[4],cam[5]}.unit();
    view.right=Vec{0.,0.,1.}.cross(view.eye).unit();
    view.up=view.eye.cross(view.right); view.scale=n/cam[6];
    Vec sun=Vec{-.35,-.48,1.}.unit();
    Vec half=(sun+view.eye).unit();
    std::vector<float> depth(n*n,-1000.f);
    for(int t=0; t<triangles; ++t,mesh+=10) {
        int index=(int)mesh[9];
        const double* m=transforms+index*16;
        const double* mat=palette+index*4;
        Vec pts[3],scr[3],ground[3];
        for(int j=0;j<3;++j) {
            const float* v=mesh+j*3;
            auto mul=[&](int k){return m[k]*v[0]+m[k+1]*v[1]+m[k+2]*v[2]+m[k+3];};
            pts[j]={mul(0),mul(4),mul(8)};
            scr[j]=view.screen(pts[j]);
            ground[j]=view.screen(pts[j]-sun*(pts[j].z/sun.z));
        }
        Vec normal=(pts[1]-pts[0]).cross(pts[2]-pts[0]).unit();
        double diffuse=.57+.42*max(0.,normal.dot(sun))+.12*max(0.,normal.dot(view.eye));
        double spec=std::pow(max(0.,normal.dot(half)),24.)*mat[3];
        Vec base=Vec{mat[0],mat[1],mat[2]}*diffuse+Vec{1.,1.,1.}*spec;
        fill(scr,n,base,out,depth.data(),nullptr);
        fill(ground,n,{},nullptr,nullptr,shade);
    }
    // 独立微小传感器噪声用于合成相机。每次读取有自己的时间标识，不能据像素差推断真机新鲜度。
    for(int i=0;i<n*n;i++){
        mask[i]=(depth[i]<-999)?255:0;
        int noise=int(random32(seed)%7)-3;
        for(int c=0;c<3;c++) out[3*i+c]=channel(out[3*i+c]+noise);
    }
}
