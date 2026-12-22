// Two-dimensional unsteady flow past an input profile rasterized by wind_tunnel.py.
// D2Q9 stream by pulling post-collision distributions; two relaxation times.
// Lattice x increases downstream. y is positive upwards. Velocity samples
// stored as int16 pairs scaled by 10000 / U (zero inside solid).
#include <cuda_runtime.h>
#include <cstdio>
#include <cmath>
#include <vector>
#include <algorithm>
#include <cstdlib>
#define CK(a) do {cudaError_t e=(a); if(e!=cudaSuccess){fprintf(stderr,"CUDA: %s\n",cudaGetErrorString(e));exit(3);}}while(0)
constexpr float U=0.064f;
__device__ __constant__ int dx[9]={0,1,0,-1,0,1,-1,-1,1},dy[9]={0,0,1,0,-1,1,1,-1,-1};
__device__ __constant__ int opp[9]={0,3,4,1,2,7,8,5,6};
__device__ __forceinline__ float wt(int i) {return i==0?4.f/9:(i<=4?1.f/9:1.f/36);}
__device__ __forceinline__ float eq(int i,float r,float u,float v){
 float eu=dx[i]*u+dy[i]*v;
 return wt(i)*r*(1+3*eu+4.5f*eu*eu-1.5f*(u*u+v*v));
}
__global__ void init(float* a,unsigned char* body,int c,float end){
 int x=blockIdx.x*blockDim.x+threadIdx.x,y=blockIdx.y*blockDim.y+threadIdx.y;
 int w=7*c,h=4*c,N=w*h,k=x+y*w;
 float X=(x+.5f)/c-2, Y=(y+.5f)/c-2;
 bool solid=body[k];
 // One identical small initial transverse disturbance, no later forcing.
 float v=.01f*U*expf(-80*((X-1.2f)*(X-1.2f)+Y*Y));
 for(int i=0;i<9;i++)a[k+i*N]=eq(i,1.f,solid?0:U,solid?0:v);
}
__global__ void step(const float* __restrict__ a,float* __restrict__ b,const unsigned char* __restrict__ body,int c,float wp,float wm,short2* crop,float4* checks,int record,float inlet,float* flow){
 int x=blockIdx.x*blockDim.x+threadIdx.x,y=blockIdx.y*blockDim.y+threadIdx.y;
 int w=7*c,h=4*c,N=w*h,k=x+y*w;
 int i0=x-3*c/2,j0=y-5*c/4;
 bool infield=record>=2 && i0>=0 && i0<3*c && j0>=0 && j0<3*c/2;
 if(body[k]){if(infield)crop[j0*3*c+i0]=make_short2(0,0);if(record) checks[k]=make_float4(1,0,0,0);return;}
 float f[9];
 #pragma unroll
 for(int i=0;i<9;i++){
  int xi=x-dx[i],yi=y-dy[i];yi+=yi<0?h:yi>=h?-h:0;
  int p=(xi<0||xi>=w?x:xi)+yi*w;
  f[i]=body[p]?a[k+opp[i]*N]:a[p+i*N];
 }
 if(x==0){ // Zou-He velocity
  float r=(f[0]+f[2]+f[4]+2*(f[3]+f[6]+f[7]))/(1-inlet);
  f[1]=f[3]+2*r*inlet/3;
  f[5]=f[7]+.5f*(f[4]-f[2])+r*inlet/6;f[8]=f[6]+.5f*(f[2]-f[4])+r*inlet/6;
 }
 if(x==w-1){ // Zou-He pressure, rho = 1, vy = 0
  float ux=f[0]+f[2]+f[4]+2*(f[1]+f[5]+f[8])-1;
  f[3]=f[1]-2*ux/3;
  f[6]=f[8]+.5f*(f[4]-f[2])-ux/6;f[7]=f[5]+.5f*(f[2]-f[4])-ux/6;
 }
 float r=f[0]+(f[1]+f[3])+(f[2]+f[4])+(f[5]+f[7])+(f[6]+f[8]);
 float u=((f[1]-f[3])+(f[5]-f[7])+(f[8]-f[6]))/r,v=((f[2]-f[4])+(f[5]-f[7])+(f[6]-f[8]))/r;
 if(record)checks[k]=make_float4(r,u/U,v/U,u*u+v*v);
 if(x==0 || x==w-1){
   int col=y+(x==0?0:h);
   flow[col]+=r*u/U;
   if(record==1||record==3){flow[col+2*h]=flow[col];flow[col]=0.f;}
 }
 if(infield)crop[j0*3*c+i0]=make_short2(__float2int_rn(u*(10000/U)),__float2int_rn(v*(10000/U)));
 float diff[9];
 #pragma unroll
 for(int i=0;i<9;i++)diff[i]=f[i]-eq(i,r,u,v);
 #pragma unroll
 for(int i=0;i<9;i++)b[k+i*N]=f[i]-.5f*((wp+wm)*diff[i]+(wp-wm)*diff[opp[i]]);
}
int main(int argc,char**argv){
 if(argc!=6)return 2;
 int C=atoi(argv[1]),W=C*7,H=C*4,N=W*H,tn=int(round(C/.064)),which=0,save=atoi(argv[3]),total=atoi(argv[4]);
 float end=float(atof(argv[2]));if(C<32||C>192||end<0.01f||end>1.95f||total<1||total>100||save<1||save>=total||C%32!=0 || tn%125!=0)return 2;
 float tau=.5f+3*U*C/600.f,wm=1.f/(.5f+.1875f/(tau-.5f));
 float *a,*b,*flow;unsigned char *mask;float4* d;short2* crop;
 CK(cudaMalloc(&flow,4*H*4));CK(cudaMemset(flow,0,4*H*4));std::vector<float> flux(2*H);
 int size=3*C*(3*C/2);
 CK(cudaMalloc(&a,N*9*4));CK(cudaMalloc(&b,N*9*4));CK(cudaMalloc(&mask,N));CK(cudaMalloc(&d,N*16));CK(cudaMalloc(&crop,size*4));
 dim3 blk(32,8),g(W/32,H/8);
 std::vector<unsigned char> input(N); FILE *fp=fopen(argv[5],"rb");if(!fp)return 4;
 if(fread(input.data(),1,N,fp)!=N || fgetc(fp)!=EOF)return 5;
 fclose(fp);CK(cudaMemcpy(mask,input.data(),N,cudaMemcpyHostToDevice));
 init<<<g,blk>>>(a,mask,C,end);
 std::vector<float4> stat(N);std::vector<short2> frame(size);
 char name[100];sprintf(name,"probe_%d_%d.csv",C,which);FILE *out=fopen(name,"w");
 if(!out)return 8;fprintf(out,"t,rhomin,rhomax,rhoavg,maxmach,fluxin,fluxout,u125,v125,uhalf,vhalf,minrear,vwake\n");
 sprintf(name,"flow_%d_%d.bin",C,which);FILE *fld=save?fopen(name,"wb"):nullptr;
 printf("%d %d: steps/unit=%d tau+=%.6f tau-=%.6f\n",C,which,tn,tau,1/wm);fflush(stdout);
 for(int t=1;t<=tn*total;t++){
  bool check=t%(tn/25)==0, snap=save && t>=tn*save && t%(tn/125)==0;
  float inlet=U;
  step<<<g,blk>>>(a,b,mask,C,1.f/tau,wm,crop,d,(snap?2:0)+(check?1:0),inlet,flow);std::swap(a,b);
  if(snap){CK(cudaMemcpy(frame.data(),crop,size*4,cudaMemcpyDeviceToHost)); if(!fld||fwrite(frame.data(),4,size,fld)!=size)return 6;}
  if(check){
   CK(cudaMemcpy(stat.data(),d,N*16,cudaMemcpyDeviceToHost));
   float lo=10,hi=-10,ma=0,minu=10;double sum=0,fin=0,fout=0,vr=0;
   for(auto p:stat){if(!std::isfinite(p.x+p.y+p.z+p.w)){printf("unstable %d\n",t);return 5;}lo=fmin(lo,p.x);hi=fmax(hi,p.x);ma=fmax(ma,p.w);sum+=p.x;}
   CK(cudaMemcpy(flux.data(),flow+2*H,2*H*4,cudaMemcpyDeviceToHost));
   for(int j=0;j<H;j++){fin+=flux[j]/(tn/25);fout+=flux[H+j]/(tn/25);}
   for(int x=int(C*(2+end));x<int(C*(2.5+end));x++)minu=fmin(minu,stat[H/2*W+x].y);
   for(int y=H/2-C/2;y<H/2+C/2;y++)for(int x=C*3;x<C*4;x++){double v=stat[y*W+x].z;vr+=v*v;}
   auto p=stat[H/2*W+13*C/4],q=stat[H/2*W+int(C*(2.5+end))];
   fprintf(out,"%.4f,%.7f,%.7f,%.8f,%.7f,%.7f,%.7f,%.6f,%.6f,%.6f,%.6f,%.6f,%.6f\n",double(t)/tn,lo,hi,sum/N,sqrt(ma*3),fin/H,fout/H,p.y,p.z,q.y,q.z,minu,sqrt(vr/(C*C)));
   if(t%(tn*2)==0){printf("T%2d rho %.5f..%.5f vProbe %.4f rearMin %.4f wakeRMS %.4f\n",t/tn,lo,hi,p.z,minu,sqrt(vr/(C*C)));fflush(stdout);fflush(out);}
  }
 }
 if(fld && fclose(fld))return 7;fclose(out);return 0;
}
