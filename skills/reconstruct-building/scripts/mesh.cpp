// Component and surface audit. Coordinates in metres. Compile with clang++ -O3 -std=c++17.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdio>
#include <vector>
#include <map>
#include <set>
#include <numeric>
#include <string>
#include <fstream>
#include <iomanip>
using namespace std;
struct P {
 double x,y,z;
 double operator[](int k)const{return k? k==1?y:z:x;}
 P operator+(P q)const{return{x+q.x,y+q.y,z+q.z};}
 P operator-(P q)const{return{x-q.x,y-q.y,z-q.z};}
 P operator*(double f)const{return{x*f,y*f,z*f};}
 double dot(P b)const{return x*b.x+y*b.y+z*b.z;}
 P cross(P b)const{return{y*b.z-z*b.y,z*b.x-x*b.z,x*b.y-y*b.x};}
 double sq()const{return dot(*this);}
};
ostream& operator<<(ostream& o,P p){return o<<p.x<<" "<<p.y<<" "<<p.z;}
struct Box{
 P l={1e9,1e9,1e9},h={-1e9,-1e9,-1e9};
 void add(P v){l={min(l.x,v.x),min(l.y,v.y),min(l.z,v.z)};h={max(h.x,v.x),max(h.y,v.y),max(h.z,v.z)};}
 void add(Box v){add(v.l);add(v.h);}
 double d(const Box& b)const{
  P s=l-b.h,t=b.l-h;
  return P{max(0.,max(s.x,t.x)),max(0.,max(s.y,t.y)),max(0.,max(s.z,t.z))}.sq();
 }
};
vector<P> V;
vector<int> parent;
int root(int i){while(i!=parent[i]){parent[i]=parent[parent[i]];i=parent[i];}return i;}
void join(int i,int j){i=root(i);j=root(j);if(i!=j)parent[max(i,j)]=min(i,j);}
struct T{
 int i[3],o,f,m;P n;Box box;
 P p(int j)const{return V[i[j%3]];}
};
vector<T> tri;
struct Node{Box b;int start,end,left=-1,right=-1;};
vector<Node>N;
vector<int>A;
int build(int l,int r){
 int q=N.size();N.push_back({{},l,r});auto&n=N[q];
 for(int i=l;i<r;i++)n.b.add(tri[A[i]].box);
 if(r-l>7){
  P s=n.b.h-n.b.l;int k=s.x>s.y?0:1;if(s.z>s[k])k=2;
  int m=(l+r)/2;
  nth_element(A.begin()+l,A.begin()+m,A.begin()+r,[&](int i,int j){
   auto&b=tri[i].box;auto&c=tri[j].box;return b.l[k]+b.h[k]<c.l[k]+c.h[k];});
  int a=build(l,m),b=build(m,r);N[q].left=a;N[q].right=b;
 }
 return q;
}
struct Closest{
 double d=1e14;P p={},q={};int t=-1;
 void test(P a,P b){double x=(a-b).sq();if(x<d){d=x;p=a;q=b;}}
};
double clamp1(double t){return max(0.,min(1.,t));}
bool inside(P p,const T& b){
 for(int i=0;i<3;i++)if((b.p(i+1)-b.p(i)).cross(p-b.p(i)).dot(b.n)<-1e-12)return false;
 return true;
}
bool crossface(const T&a,const T&b,Closest&c){
 bool cut=false;
 for(int i=0;i<3;i++){
  P p=a.p(i),q=a.p(i+1);
  double h=(p-b.p(0)).dot(b.n),g=(q-b.p(0)).dot(b.n);
  if(h*h<c.d){P v=p-b.n*h;if(inside(v,b))c.test(p,v);}
  if((g<0)!=(h<0)){
   P v=p+(q-p)*(h/(h-g));if(inside(v,b)){c.test(v,v);cut=true;}
  }
 }
 return cut;
}
bool distancepair(const T&a,const T&b,Closest&c){
 if(crossface(a,b,c))return true;
 swap(c.p,c.q);bool cut=crossface(b,a,c);swap(c.p,c.q);
 if(cut || c.d<1e-22)return cut;
 for(int i=0;i<3;i++){
  P p=a.p(i),u=a.p(i+1)-p;
  double x=u.sq();
  for(int j=0;j<3;j++){
   P q=b.p(j),v=b.p(j+1)-q,w=p-q;
   double y=v.sq(),h=u.dot(v),s=u.dot(w),t=v.dot(w);
   double D=x*y-h*h;
   double l=D>1e-28?clamp1((h*t-s*y)/D):0.;
   double m=(t+h*l)/y;
   if(m<0){m=0;l=clamp1(-s/x);}
   else if(m>1){m=1;l=clamp1((h-s)/x);}
   c.test(p+u*l,q+v*m);
  }
 }
 return false;
}
// Shared area of two planar triangles via convex clipping
double maxWidth=0;
long long wide=0;
map<array<int,4>,array<long long,2>> contacts;
bool through(const T&a,const T&b){
 // Count transverse crossings that enter a face at least 0.1 mm from its boundary.
 const double e=1.e-4;
 for(int i=0;i<3;i++){
  P p=a.p(i),q=a.p(i+1);
  double h=(p-b.p(0)).dot(b.n),g=(q-b.p(0)).dot(b.n);
  if(min(h,g)>=-e||max(h,g)<=e)continue;
  P hit=p+(q-p)*(h/(h-g));
  bool deep=true;
  for(int k=0;k<3;k++){
   P d=b.p(k+1)-b.p(k);
   if(d.cross(hit-b.p(k)).dot(b.n)<e*sqrt(d.sq()))deep=false;
  }
  if(deep)return true;
 }
 return false;
}
double overlap(const T&a,const T&b){
 P p[12]={a.p(0),a.p(1),a.p(2)},q[12];int n=3;
 for(int i=0;i<3 && n>2;i++){
  P base=b.p(i),v=b.n.cross(b.p(i+1)-base);int m=0;
  for(int j=0;j<n;j++){
   P s=p[j],t=p[(j+1)%n];double x=(s-base).dot(v),y=(t-base).dot(v);
   if(x>=0)q[m++]=s;
   if((x<0)!=(y<0))q[m++]=s+(t-s)*(x/(x-y));
  }
  n=m;for(int j=0;j<m;j++)p[j]=q[j];
 }
 P area={};for(int j=2;j<n;j++)area=area+(p[j-1]-p[0]).cross(p[j]-p[0]);double size=sqrt(area.sq())*.5;
 if(size>1e-8){
  double width=1e10;
  for(int i=0;i<n;i++){
   P v=a.n.cross(p[(i+1)%n]-p[i]);if(v.sq()<1e-23)continue;
   double L=1e9,H=-1e9;
   for(int k=0;k<n;k++){double u=(p[k]-p[i]).dot(v);L=min(L,u);H=max(H,u);}
   width=min(width,(H-L)/sqrt(v.sq()));
  }
  maxWidth=max(width,maxWidth);if(width>.0001)wide++;
 }
 return size;
}
using Poly=vector<P>;
long long crosses=0,co=0;double total=0;
ofstream pairs;
const double eps=0.00001;
void check(int i,int id){
 const auto& a=tri[i];auto&n=N[id];if(a.box.d(n.b)>eps*eps)return;
 if(n.left!=-1){check(i,n.left);check(i,n.right);return;}
 for(int k=n.start;k<n.end;k++){
  int j=A[k];if(i>=j)continue;
  auto&b=tri[j];if(a.box.d(b.box)>eps*eps)continue;
  if(a.o==b.o && a.f==b.f)continue;
  bool shared=false;for(int x:a.i)for(int y:b.i)if(x==y)shared=true;
  double cosab=a.n.dot(b.n);
  if(abs(cosab)>1-1e-9){
   if(abs((a.p(0)-b.p(0)).dot(a.n))>eps)continue;
   double v=overlap(a,b);
   if(v>1e-8){
    
    co++;total+=v;join(a.i[0],b.i[0]);
    if(v>1e-8)pairs<<a.o<<" "<<a.f<<" "<<a.m<<" "<<b.o<<" "<<b.f<<" "<<b.m<<" "<<v<<" "<<cosab<<" "<<(a.p(0)+a.p(1)+a.p(2))*(1./3)<<"\n";
    continue;
   }
  }
  if(shared)continue;
  Closest c;
  bool hit=distancepair(a,b,c);
  if(c.d<=eps*eps){join(a.i[0],b.i[0]);if(hit && abs(cosab)<.99999999){
   crosses++;
   {
    auto &row=contacts[{a.o,a.m,b.o,b.m}];row[0]++;
    if(through(a,b)||through(b,a))row[1]++;
   }
  }}
 }
}
void nearest(int i,int id,int owner,Closest&best){
 auto&n=N[id];auto&a=tri[i];
 if(a.box.d(n.b)>=best.d)return;
 if(n.left>=0){
  int x=n.left,y=n.right;
  if(a.box.d(N[x].b)>a.box.d(N[y].b))swap(x,y);
  nearest(i,x,owner,best);nearest(i,y,owner,best);return;
 }
 for(int k=n.start;k<n.end;k++){
  int j=A[k];auto&b=tri[j];
  if(root(b.i[0])==owner || a.box.d(b.box)>=best.d)continue;
  Closest c;c.d=best.d;distancepair(a,b,c);
  if(c.d<best.d){best=c;best.t=j;}
 }
}
#include <sstream>
#include <iostream>
set<int> glass,wall;
ofstream nearLog,paneLog;
bool ray(int id,P o,P r,double far,int i,int j){
 auto& n=N[id]; double lo=.00001,hi=far;
 for(int k=0;k<3;k++){
  if(abs(r[k])<1e-11){if(o[k]<n.b.l[k]||o[k]>n.b.h[k])return false;continue;}
  double a=(n.b.l[k]-o[k])/r[k],b=(n.b.h[k]-o[k])/r[k];
  lo=max(lo,min(a,b));hi=min(hi,max(a,b));if(lo>hi)return false;
 }
 if(n.left>=0)return ray(n.left,o,r,far,i,j)||ray(n.right,o,r,far,i,j);
 for(int k=n.start;k<n.end;k++){
  int m=A[k];if(m==i||m==j)continue;
  T& t=tri[m];double d=t.n.dot(r);if(abs(d)<1e-10)continue;
  double h=(t.p(0)-o).dot(t.n)/d;
  if(h>.00001&&h<far&&inside(o+r*h,t))return true;
 }
 return false;
}
int exposed(P o,P n,int i,int j){
 P u=n.cross(abs(n.z)<.9?P{0,0,1}:P{1,0,0});u=u*(1/sqrt(u.sq()));
 P v=n.cross(u);
 for(double s:{1.,-1.})for(P r:{n*s,n*s+u,n*s-u,n*s+v,n*s-v,n*s+u*3.+v*3.,n*s-u*3.+v*3.,n*s+u*3.-v*3.,n*s-u*3.-v*3.}){
  if(!ray(0,o,r,4.,i,j))return int(s);
 }
 return 0;
}
void closePlanes(int i,int j){
 auto&a=tri[i];auto&b=tri[j];
 if(abs(a.n.dot(b.n))<.99996)return;
 double d=(b.p(0)-a.p(0)).dot(a.n);
 if(abs(d)>.0031+sqrt((b.box.h-b.box.l).sq())*.009)return;
 Poly p={a.p(0),a.p(1),a.p(2)};
 for(int e=0;e<3;e++){
  P base=b.p(e),v=b.n.cross(b.p(e+1)-base);Poly next;
  for(int k=0;k<p.size();k++){
   P s=p[k],t=p[(k+1)%p.size()];double x=(s-base).dot(v),y=(t-base).dot(v);
   if(x>=0)next.push_back(s);
   if((x<0)!=(y<0))next.push_back(s+(t-s)*(x/(x-y)));
  }
  p.swap(next);if(p.size()<3)return;
 }
 P center={},area={};double w=1e9,low=99,high=-99;
 for(int k=0;k<p.size();k++){
  auto t=p[k],e=p[(k+1)%p.size()]-t;P v=a.n.cross(e);
  center=center+t;area=area+(t-p[0]).cross(e);
  double h=(b.p(0)-t).dot(b.n)/a.n.dot(b.n);
  low=min(low,h);high=max(high,h);
  if(v.sq()<1e-20)continue;
  double L=1e9,H=-1e9;for(P q:p){L=min(L,q.dot(v));H=max(H,q.dot(v));}
  w=min(w,(H-L)/sqrt(v.sq()));
 }
 double size=.5*sqrt(area.sq());
 if(w<.0001 || size<1e-8 || low>.003 || high<-.003)return;
 center=center*(1./p.size());
 double mid=(b.p(0)-center).dot(b.n)/a.n.dot(b.n);
 int visible=(w<.002||size<.000025)?0:exposed(center+a.n*(mid*.5),a.n,i,j);
 if(w<.001||size<.000025)return;
 nearLog<<a.o<<" "<<a.f<<" "<<a.m<<" "<<b.o<<" "<<b.f<<" "<<b.m<<" "<<low<<" "<<high<<" "<<size<<" "<<w<<" "<<visible<<" "<<center<<" "<<a.n<<" "<<mid<<"\n";
}
void panes(int i,int j){
 auto&a=tri[i];auto&b=tri[j];
 if(!glass.count(a.m)||!wall.count(b.m)||abs(a.n.z)>.62||abs(a.n.dot(b.n))>.99)return;
 if((a.box.h-a.box.l).sq()<.0225)return;
 P points[6];int count=0;
 for(auto k:{i,j}){
  auto&t=tri[k];auto&other=tri[k==i?j:i];
  for(int e=0;e<3;e++){
   P p=t.p(e),q=t.p(e+1);
   double x=(p-other.p(0)).dot(other.n),y=(q-other.p(0)).dot(other.n);
   if((x<0)==(y<0))continue;
   P pt=p+(q-p)*(x/(x-y));
   if(inside(pt,other))points[count++]=pt;
  }
 }
 if(count<2)return;
 P x=points[0],y=points[1]; double length=sqrt((x-y).sq());
 if(length<.025)return;
 P v=b.n-a.n*(a.n.dot(b.n));v=v*(.009/sqrt(v.sq()));
 P p=(x+y)*.5;
 if(!inside(p+v,a)||!inside(p-v,a))return;
 int sa=exposed(p+v,a.n,i,j),sb=exposed(p-v,a.n,i,j);
 if(sa||sb)paneLog<<a.o<<" "<<a.f<<" "<<a.m<<" "<<b.o<<" "<<b.f<<" "<<b.m<<" "<<length<<" "<<sa<<" "<<sb<<" "<<p<<" "<<a.n<<"\n";
}
void visit(int i,int id){
 auto& a=tri[i];auto& n=N[id];if(a.box.d(n.b)>.00301*.00301)return;
 if(n.left>=0){visit(i,n.left);visit(i,n.right);return;}
 for(int k=n.start;k<n.end;k++){
  int j=A[k];if(j<=i)continue;auto& b=tri[j];
  if(a.o==b.o&&a.f==b.f)continue;
  if(a.box.d(b.box)>.00301*.00301)continue;
  closePlanes(i,j);panes(i,j);panes(j,i);
 }
}


void first(int id,P o,P r,double &far,int& which){
 auto& n=N[id]; double lo=.00001,hi=far;
 for(int k=0;k<3;k++){
  if(abs(r[k])<1e-11){if(o[k]<n.b.l[k]||o[k]>n.b.h[k])return;continue;}
  double a=(n.b.l[k]-o[k])/r[k],b=(n.b.h[k]-o[k])/r[k];
  lo=max(lo,min(a,b));hi=min(hi,max(a,b));if(lo>hi)return;
 }
 if(n.left>=0){first(n.left,o,r,far,which);first(n.right,o,r,far,which);return;}
 for(int k=n.start;k<n.end;k++){
  int m=A[k];T& t=tri[m];if(!wall.count(t.m))continue;
  double d=t.n.dot(r);if(abs(d)<1e-10)continue;
  double h=(t.p(0)-o).dot(t.n)/d;
  if(h>.00001&&h<far&&inside(o+r*h,t)){which=m;far=h;}
 }
}
void oblique(string file){
 ifstream in(file+".angles");ofstream report(file+".obstructed");
 int num,index,hit;double x,y,z,u,v,w,d;
 while(in>>num>>index>>x>>y>>z>>u>>v>>w>>d){
  hit=-1; first(0,{x,y,z},{u,v,w},d,hit);
  if(hit>=0){auto&t=tri[hit];report<<num<<" "<<index<<" "<<t.o<<" "<<t.f<<" "<<t.m<<" "<<x+u*d<<" "<<y+v*d<<" "<<z+w*d<<"\n";}
 }
}

int main(int argc,char**argv){
 if(argc!=4)return 3;
 string file=argv[1];FILE*fp=fopen((file+".bin").c_str(),"rb");if(!fp)return 2;
 int h[3],zero=0;
 while(fread(h,4,3,fp)==3){
  int first=V.size();
  for(int i=0;i<h[0];i++){float v[3];if(fread(v,4,3,fp)!=3)return 4;V.push_back({v[0],v[1],v[2]});parent.push_back(first+i);}
  for(int i=0;i<h[1];i++){
   int u[5];if(fread(u,4,5,fp)!=5)return 5;T a={{u[0]+first,u[1]+first,u[2]+first},h[2],u[3],u[4]};
   a.n=(a.p(1)-a.p(0)).cross(a.p(2)-a.p(0));
   if(a.n.sq()<4e-20){zero++;continue;}
   a.n=a.n*(1./sqrt(a.n.sq()));
   for(int v:a.i){join(a.i[0],v);a.box.add(V[v]);}
   tri.push_back(a);
  }
 }
 fclose(fp);
 if(tri.empty())return 5;
 A.resize(tri.size());iota(A.begin(),A.end(),0);N.reserve(tri.size()/2);build(0,A.size());
 int x;istringstream g(argv[2]),w(argv[3]);
 while(g>>x)glass.insert(x);
 while(w>>x)wall.insert(x);
 oblique(file);
 nearLog.open(file+".near");paneLog.open(file+".panes");nearLog<<setprecision(10);
 for(int i=0;i<tri.size();i++)visit(i,0);
 pairs.open(file+".flat");pairs<<setprecision(9);
 for(int i=0;i<(int)tri.size();i++)check(i,0);
 pairs.close();
 map<int,vector<int>> groups;
 for(int i=0;i<(int)tri.size();i++)groups[root(tri[i].i[0])].push_back(i);
 int main=-1;for(auto&[id,g]:groups)if(main<0||g.size()>groups.at(main).size())main=id;
 ofstream f(file+".gaps");f<<setprecision(9);
 ofstream raw(file+".roots",ios::binary);
 for(int j=0;j<(int)V.size();j++){int a=root(j);raw.write((char*)&a,4);}
 for(auto&[id,g]:groups){
  if(id==main)continue;
  Closest best;Box b;int k=-1;
  for(int i:g){b.add(tri[i].box);double old=best.d;nearest(i,0,id,best);if(best.d<old)k=i;}
  if(k<0)return 6;
  auto&a=tri[k];auto&r=tri[best.t];
  f<<id<<" "<<a.o<<" "<<a.m<<" "<<g.size()<<" "<<sqrt(best.d)<<" "<<root(r.i[0])<<" "<<r.o<<" "<<r.m<<" "<<best.p<<" "<<best.q<<" "<<b.l<<" "<<b.h<<"\n";
 }
 ofstream dims(file+".width");dims<<setprecision(9)<<maxWidth<<" "<<wide<<"\n";
 ofstream types(file+".joint");
 for(auto&[key,row]:contacts)types<<key[0]<<" "<<key[1]<<" "<<key[2]<<" "<<key[3]<<" "<<row[0]<<" "<<row[1]<<"\n";
 ofstream st(file+".stats");
 st<<tri.size()<<" "<<main<<" "<<groups.size()-1<<" "<<co<<" "<<total<<" "<<crosses<<" "<<zero<<"\n";
 printf("%s: %lu triangles, %lu isolated groups, %lld coplanar pairs (%.4f m2), %lld non-adjacent crossing pairs, %d degenerate\n",file.c_str(),tri.size(),groups.size()-1,co,total,crosses,zero);
}
