// D3Q19 TRT at Re 240, regularized second-order collision at Re 600.
// x inlet fixed equilibrium, outlet zero gradient. Periodic y and z.
#include <cuda_runtime.h>
#include <cstdio>
#include <cstdlib>
#include <vector>
#include <cmath>
#define CK(x) do {auto err=(x);if(err!=cudaSuccess){fprintf(stderr,"%s\n",cudaGetErrorString(err));exit(3);}}while(0)
constexpr float U=.064f;
__device__ __constant__ int dx[19]={0,1,-1,0,0,0,0,1,-1,1,-1,1,-1,1,-1,0,0,0,0};
__device__ __constant__ int dy[19]={0,0,0,1,-1,0,0,1,-1,-1,1,0,0,0,0,1,-1,1,-1};
__device__ __constant__ int dz[19]={0,0,0,0,0,1,-1,0,0,0,0,1,-1,-1,1,1,-1,-1,1};
__device__ float eq(int i,float r,float u,float v,float w){
 float e=dx[i]*u+dy[i]*v+dz[i]*w;
 return r*(i==0?1.f/3:i<=6?1.f/18:1.f/36)*(1+3*e+4.5f*e*e-1.5f*(u*u+v*v+w*w));
}
struct Grid{int C,X,H,N;float op,om;};
__global__ void update(Grid g,const unsigned char* body,const float* __restrict__ a,float* __restrict__ b,bool init,bool save,short4* crop,float4* stats){
 int k=blockIdx.x*blockDim.x+threadIdx.x;
 if(k>=g.N)return;
 int x=k%g.X,y=k/g.X%g.H,z=k/(g.X*g.H);
 int i0=x-3*g.C/2,j0=y-5*g.C/4,l0=z-g.C/2;
 bool inside=i0>=0&&i0<3*g.C&&j0>=0&&j0<3*g.C/2&&l0>=0&&l0<3*g.C;
 int m=(l0*(3*g.C/2)+j0)*3*g.C+i0;
 if(body[k]){
  if(save){stats[k]=make_float4(1,0,0,0);if(inside)crop[m]=make_short4(0,0,0,0);}
  return;
 }
 if(init||!x){
  float p=(x+.5f)/g.C-3.2f,q=(y+.5f)/g.C-2.f;
  float v=init?.01f*U*expf(-80*(p*p+q*q)):0;
  if(save)stats[k]=make_float4(1,U,v,0);
  for(int i=0;i<19;i++)b[i*g.N+k]=eq(i,1,U,v,0);
  return;
 }
 float f[19],r=0,u=0,v=0,w=0;
 #pragma unroll
 for(int i=0;i<19;i++){
  int xx=(x==g.X-1?x-1:x)-dx[i],yy=y-dy[i],zz=z-dz[i];
  yy+=(yy<0?g.H:yy==g.H?-g.H:0);zz+=(zz<0?g.H:zz==g.H?-g.H:0);
  int t=(zz*g.H+yy)*g.X+xx,opp=i==0?0:(i%2==1?i+1:i-1);
  f[i]=body[t]?a[opp*g.N+k]:a[i*g.N+t];
  r+=f[i];u+=f[i]*dx[i];v+=f[i]*dy[i];w+=f[i]*dz[i];
 }
 u/=r;v/=r;w/=r;
 if(save){
  stats[k]=make_float4(r,u,v,w);
  if(inside)crop[m]=make_short4(__float2int_rn(u*(10000/U)),__float2int_rn(v*(10000/U)),__float2int_rn(w*(10000/U)),1);
 }
 if(g.om==0){
  float xx=0,yy=0,zz=0,xy=0,xz=0,yz=0;
  #pragma unroll
  for(int i=1;i<19;i++){
   float d=f[i]-eq(i,r,u,v,w);
   xx+=dx[i]*dx[i]*d;yy+=dy[i]*dy[i]*d;zz+=dz[i]*dz[i]*d;
   xy+=dx[i]*dy[i]*d;xz+=dx[i]*dz[i]*d;yz+=dy[i]*dz[i]*d;
  }
  #pragma unroll
  for(int i=0;i<19;i++){
   float a=dx[i],e=dy[i],c=dz[i],wt=i==0?1.f/3:i<=6?1.f/18:1.f/36;
   float q=(a*a-1.f/3)*xx+(e*e-1.f/3)*yy+(c*c-1.f/3)*zz+2*(a*e*xy+a*c*xz+e*c*yz);
   b[k+i*g.N]=eq(i,r,u,v,w)+(1-g.op)*4.5f*wt*q;
  }
  return;
 }
 b[k]=f[0]-g.op*(f[0]-eq(0,r,u,v,w));
 #pragma unroll
 for(int i=1;i<19;i+=2){
  float d=f[i]-eq(i,r,u,v,w),e=f[i+1]-eq(i+1,r,u,v,w);
  float even=.5f*g.op*(d+e),odd=.5f*g.om*(d-e);
  b[k+i*g.N]=f[i]-even-odd;b[k+(i+1)*g.N]=f[i+1]-even+odd;
 }
}
int main(int argc,char**argv){
 if(argc!=5)return 2;
 int c=atoi(argv[1]),units=atoi(argv[2]);if((c!=32&&c!=48)||units<1||units>60)return 2;
 int re=atoi(argv[4]);if(re!=240&&re!=600)return 2;
 int n=112*c*c*c,count=3*c*3*c/2*3*c;float h=3.f*U*c/re;
 Grid g{c,7*c,4*c,n,1/(.5f+h),re==600?0:1/(.5f+.1875f/h)};
 std::vector<unsigned char> mask(n);FILE* file=fopen(argv[3],"rb");
 if(!file||fread(mask.data(),1,n,file)!=n||fgetc(file)!=EOF)return 4;fclose(file);
 float *a,*b;unsigned char* body;short4* out;float4* q;
 CK(cudaMalloc(&body,n));CK(cudaMemcpy(body,mask.data(),n,cudaMemcpyHostToDevice));
 CK(cudaMalloc(&a,76ull*n));CK(cudaMalloc(&b,76ull*n));CK(cudaMalloc(&q,16ull*n));CK(cudaMalloc(&out,8ull*count));
 std::vector<short4> buf(count);std::vector<float4> stats(n);
 auto v=fopen("velocity.bin","wb"),log=fopen("checks.csv","w");if(!v||!log)return 5;
 fprintf(log,"time,rho_min,rho_max,max_mach,mid_v,tip_w,max_abs_w,inflow,outflow\n");
 int ticks=c*1000/64;
 for(int it=0;it<=units*ticks;it++){
  bool check=it>0&&it%(ticks/2)==0;
  bool record=it>0&&it>=(units-16)*ticks&&it%(ticks/10)==0;
  update<<<n/128,128>>>(g,body,a,b,it==0,check||record,out,q);std::swap(a,b);
  if(it%50==0)CK(cudaDeviceSynchronize());
  if(record){CK(cudaMemcpy(buf.data(),out,8ull*count,cudaMemcpyDeviceToHost));if(fwrite(buf.data(),8,count,v)!=count)return 6;}
  if(check){
   CK(cudaMemcpy(stats.data(),q,16ull*n,cudaMemcpyDeviceToHost));
   float lo=2,hi=0,peak=0,side=0;double in=0,ex=0;
   for(int j=0;j<n;j++){auto s=stats[j];float speed=s.y*s.y+s.z*s.z+s.w*s.w;
    if(!std::isfinite(s.x+speed)||s.x<.7f||s.x>1.3f||speed>.3f)return 8;
    lo=fminf(lo,s.x);hi=fmaxf(hi,s.x);peak=fmaxf(peak,speed);side=fmaxf(side,fabsf(s.w));
    if(j%g.X==0)in+=s.x*s.y;if(j%g.X==g.X-1)ex+=s.x*s.y;
   }
   int center=(2*c*g.H+2*c)*g.X+3*c,tip=(3*c*g.H+2*c)*g.X+2*c;
   fprintf(log,"%.2f,%.7g,%.7g,%.7g,%.7g,%.7g,%.7g,%.7g,%.7g\n",double(it)/ticks,lo,hi,sqrtf(3*peak),stats[center].z/U,stats[tip].w/U,side/U,in,ex);fflush(log);
  }
 }
 fclose(log);return fclose(v)?7:0;
}
