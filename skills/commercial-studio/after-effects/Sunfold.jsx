// Sunfold - an editable 9.6-second fictional spot.
// Run this file from After Effects. It adds a folder and leaves saving to you.
(function () {
#include "Studio.jsxinc"
#include "Exposure.jsxinc"
    function make() {
        var project=app.project || app.newProject();
        var FPS=30, N=288, W=1920, H=1080;
        var folder=project.items.addFolder("Sunfold   /   Commercial Studio");
        function comp(name,n) {
            var c=project.items.addComp(name,W,H,1,n/FPS,FPS);
            c.parentFolder=folder;c.motionBlur=true;c.shutterAngle=142;c.shutterPhase=-71;
            c.motionBlurSamplesPerFrame=8;c.motionBlurAdaptiveSampleLimit=32;
            c.comment="Fictional design study. Times and app data are illustrative.";
            return c;
        }
        function color(code) {
            var n=parseInt(code,16);
            return [((n>>16)&255)/255,((n>>8)&255)/255,(n&255)/255];
        }
        var ink="101F3E",paper="FCF6E7",blue="2146CC",red="F94C24",milk="FFF9DF",gold="FFCC59";
        var seed=294112;
        function random() {seed=seed*16807%2147483647;return seed/2147483647;}
        function pi(a){return a*Math.PI/180;}
        function vec(cx,cy,r,a){return [cx+Math.cos(pi(a))*r,cy+Math.sin(pi(a))*r];}
        function setup(l,x,y) {
            var t=l.transform;
            if(t.position.isSeparationLeader && t.position.dimensionsSeparated)t.position.dimensionsSeparated=false;
            t.anchorPoint.setValue([0,0]);t.position.setValue([x,y]);return l;
        }
        function shape(c,name,x,y) {
            var l=setup(c.layers.addShape(),x||0,y||0);l.name=name;l.label=10;return l;
        }
        function group(l) {
            return l.property("ADBE Root Vectors Group").addProperty("ADBE Vector Group").property("ADBE Vectors Group");
        }
        function paint(g,col,w) {
            var p;
            if(w){
                p=g.addProperty("ADBE Vector Graphic - Stroke");
                p.property("ADBE Vector Stroke Color").setValue(color(col));
                p.property("ADBE Vector Stroke Width").setValue(w);
                p.property("ADBE Vector Stroke Line Cap").setValue(2);
                p.property("ADBE Vector Stroke Line Join").setValue(2);
            }else{
                p=g.addProperty("ADBE Vector Graphic - Fill");
                p.property("ADBE Vector Fill Color").setValue(color(col));
            }
        }
        function path(g,v,closed,ins,outs) {
            var a=new Shape(),zero=[];
            for(var j=0;j<v.length;j++)zero.push([0,0]);
            a.vertices=v;a.inTangents=ins||zero;a.outTangents=outs||zero;a.closed=closed;
            var p=g.addProperty("ADBE Vector Shape - Group").property("ADBE Vector Shape");p.setValue(a);
        }
        function poly(c,name,v,col) {
            var l=shape(c,name,0,0),g=group(l);path(g,v,true);paint(g,col);return l;
        }
        function bg(c,col) {return poly(c,"Stock",[[-20,-20],[W+20,-20],[W+20,H+20],[-20,H+20]],col);}
        function orb(c,name,x,y,d,col,w) {
            var l=shape(c,name,x,y),g=group(l);
            g.addProperty("ADBE Vector Shape - Ellipse").property("ADBE Vector Ellipse Size").setValue([d,d]);
            paint(g,col,w);return l;
        }
        function line(c,name,v,col,w) {
            var l=shape(c,name,0,0),g=group(l);path(g,v,false);paint(g,col,w);return l;
        }
        function fx(l,n) {return l.property("ADBE Effect Parade").addProperty(n);}
        function shade(l,x,y,x2,y2,col,col2,radial) {
            var s=fx(l,"ADBE Ramp");
            s.property(1).setValue([x,y]);s.property(2).setValue(color(col));
            s.property(3).setValue([x2,y2]);s.property(4).setValue(color(col2));
            s.property(5).setValue(radial?2:1);s.property(6).setValue(6);return l;
        }
        function grain(c,amt) {
            var l=bg(c,"777777");l.name="Static paper grain";
            var z=fx(l,"ADBE Fractal Noise");z.property(4).setValue(156);z.property(10).setValue(3.5);z.property(16).setValue(3);
            l.blendingMode=BlendingMode.OVERLAY;l.transform.opacity.setValue(amt);return l;
        }
        function alpha(l,q) {l.transform.opacity.setValue(q);return l;}
        function keys(p,seq) {
            var k,s,v,i,j,dim,u,a,b,zero=p.value.length===3?[0,0,0]:[0,0];
            for(j=0;j<seq.length;j++) {
                s=seq[j];v=s[1];p.setValueAtTime(s[0]/FPS,v);
                k=p.nearestKeyIndex(s[0]/FPS);
                if(p.isSpatial) {
                    p.setSpatialContinuousAtKey(k,false);p.setSpatialAutoBezierAtKey(k,false);
                    p.setSpatialTangentsAtKey(k,zero,zero);
                }
                if(s.length<3) {
                    p.setInterpolationTypeAtKey(k,KeyframeInterpolationType.LINEAR,KeyframeInterpolationType.LINEAR);
                } else {
                    dim=p.isSpatial||typeof v==="number"?1:(p.propertyValueType===PropertyValueType.ThreeD?3:2);
                    a=[];b=[];
                    for(i=0;i<dim;i++) {
                        a.push(new KeyframeEase(0,s[2]));b.push(new KeyframeEase(0,s.length>3?s[3]:s[2]));
                    }
                    p.setInterpolationTypeAtKey(k,KeyframeInterpolationType.BEZIER,KeyframeInterpolationType.BEZIER);
                    p.setTemporalEaseAtKey(k,a,b);
                }
            }
        }
        function move(l,seq){l.motionBlur=true;keys(l.transform.position,seq);return l;}
        function fade(l,seq){keys(l.transform.opacity,seq);return l;}
        function spin(l,seq){l.motionBlur=true;keys(l.transform.property("ADBE Rotate Z"),seq);return l;}
        function zoom(l,seq){
            var a=[],i;
            for(i=0;i<seq.length;i++){var row=seq[i].slice(0);row[1]=[row[1],row[1]];a.push(row);}
            l.motionBlur=true;keys(l.transform.scale,a);return l;
        }
        function draw(l,start,stop){
            var t=l.property("ADBE Root Vectors Group").addProperty("ADBE Vector Filter - Trim");
            keys(t.property("ADBE Vector Trim End"),[[start,0,24,12],[stop,100,68]]);
            return l;
        }
        // Text is set on a baseline. The width limit adapts to font metrics.
        var roman="TimesNewRomanPSMT",italic="TimesNewRomanPS-ItalicMT",sans="Arial-BoldMT",mono="CourierNewPS-BoldMT";
        function label(c,word,x,y,size,col,face,width,spacing,align) {
            var l=setup(c.layers.addText(word),x,y),p=l.property("ADBE Text Properties").property("ADBE Text Document"),d=p.value;
            d.resetCharStyle();d.resetParagraphStyle();d.font=face;d.fontSize=size;d.applyFill=true;
            d.applyStroke=false;d.fillColor=color(col);d.fauxBold=false;d.fauxItalic=false;
            d.tracking=spacing===undefined?-46:spacing;d.justification=ParagraphJustification.LEFT_JUSTIFY;
            p.setValue(d);
            var r=l.sourceRectAtTime(0,false),scale=Math.min(100,width*100/Math.max(1,r.width));
            l.transform.anchorPoint.setValue([r.left+(align||0)*r.width,0]);
            l.transform.scale.setValue([scale,scale]);l.name=word;l.label=2;
            return l;
        }
        function appear(l,f,d,dx,dy){
            var p=l.transform.position.value;
            l.inPoint=f/FPS;
            move(l,[[f,[p[0]+dx,p[1]+dy],18],[f+d,[p[0],p[1]],76]]);
            fade(l,[[f,0],[f+Math.ceil(.55*d),100,41]]);return l;
        }
        function plus(c,x,y,col){
            var l=shape(c,"Registration",x,y),g=group(l);
            path(g,[[-10,0],[10,0]],false);path(g,[[0,-10],[0,10]],false);paint(g,col,2);return l;
        }
        function sweep(c,name,x,y,w,col,f) {
            var v=[];
            for(var i=0;i<=56;i++){
                var p=i/56;
                v.push([x+p*w,y-12*Math.sin(pi(177*p))-5*p+Math.sin(i*.285)*1.3]);
            }
            return draw(line(c,name,v,col,6),f,f+13);
        }
        // The same coastline appears twice, at different hours. Each depth has a
        // separate silhouette and a slightly different amount of camera travel.
        function ridge(c,name,ridgePts,base,facet,floor,jag,drift,n) {
            var l=shape(c,name),i,j,p,a,b,v=[],t,y,peaks=[];
            for(i=1;i<ridgePts.length;i++){
                a=ridgePts[i-1];b=ridgePts[i];v.push(a);
                var count=Math.max(3,Math.round((b[0]-a[0])/9));
                for(j=1;j<count;j++){
                    t=j/count;
                    y=a[1]*(1-t)+b[1]*t+Math.sin(t*Math.PI)*jag*(.65*Math.sin(t*Math.PI*3+i)+.62*random()-.31);
                    v.push([a[0]+t*(b[0]-a[0]),y]);
                }
            }
            v.push(ridgePts[ridgePts.length-1],[ridgePts[ridgePts.length-1][0],floor],[ridgePts[0][0],floor]);
            var g=group(l);path(g,v,true);paint(g,base);
            if(facet){
                for(i=1;i<ridgePts.length-1;i++){
                    p=ridgePts[i];a=ridgePts[i-1];b=ridgePts[i+1];
                    if(a[1]<p[1]+15 || b[1]<p[1]+15)continue;
                    var w=Math.min(110,(b[0]-p[0])*.64);
                    g=group(l);path(g,[[p[0],p[1]+1],[p[0]+w,p[1]+(b[1]-p[1])*.64+2],
                       [p[0]+w*.81,p[1]+(b[1]-p[1])*.53+13],[p[0]+w*1.17,p[1]+(b[1]-p[1])*.72+29],
                       [p[0]+w*.29,p[1]+22],[p[0]+w*.32,p[1]+43],[p[0]+w*.14,p[1]+20]],true);
                    paint(g,facet);
                }
            }
            if(drift)move(l,[[0,[drift*.48,0]],[n-1,[-drift*.52,0]]]);
            return l;
        }
        function pines(l,a,b,count,base,height,shade) {
            var g=group(l),r,x,y,h,w,v,k;
            for(var i=0;i<count;i++){
                r=(i+random())/count;x=a+(b-a)*r;y=base(r);h=height(r)*(.46+random()*.65);w=h*(.069+random()*.057);
                v=[[x-w*.15,y+8],[x-w*.15,y-h*.13],[x-w,y-h*.12]];
                for(k=0;k<3;k++) v.push([x-w*(.44-k*.12),y-h*(.41+k*.176)],[x-w*(.85-k*.24),y-h*(.36+k*.176)]);
                v.push([x,y-h]);
                for(k=2;k>=0;k--)v.push([x+w*(.85-k*.24),y-h*(.36+k*.176)],[x+w*(.44-k*.12),y-h*(.41+k*.176)]);
                v.push([x+w,y-h*.12],[x+w*.15,y-h*.13],[x+w*.15,y+8]);path(g,v,true);
            }
            paint(g,shade);
        }
        function bird(c,x,y,s,dist,n,delay) {
            var l=shape(c,"Swallow",x,y),g=group(l);
            var points=[[-32,-10],[-14,-9],[-1,2],[13,-9],[28,-13],[10,-4],[0,8],[-12,-1]];
            var tang=[[-2,-1],[-6,-3],[-7,-6],[-8,5],[-6,1],[5,-4],[5,-1],[4,1]];
            var out=[[9,0],[6,3],[8,-4],[6,-3],[-8,2],[-7,4],[-6,-1],[-6,-5]];
            path(g,points,true,tang,out);paint(g,"232453");
            var a=[[0,[s,.8*s]]];
            for(var k=1;k<9;k++)a.push([delay+k*9,[s,(k%2?.13:1.08)*s],43]);
            keys(l.transform.scale,a);
            move(l,[[0,[x,y]],[n-1,[x-dist,y-76],54]]);
            spin(l,[[0,-12],[43,9,52],[n-1,-8]]);return l;
        }
        function coast(dusk,n){
            var c=comp(dusk?"03   The last light":"01   The midday view",n);
            var s=bg(c,paper),m,w,i,g,k;
            if(dusk)shade(s,1450,790,1300,-65,"FF8D54","FFEAC7");
            else shade(s,1180,165,1350,744,"3B79ED","CBE6EC");
            var sunX=dusk?1533:1338,sunY=dusk?445:322;
            var haze=orb(c,"Haze",sunX,sunY,dusk?615:454,dusk?"FFD878":milk);
            alpha(haze,17);
            var ray=shape(c,"Etched light",sunX,sunY);
            g=group(ray);
            for(i=0;i<108;i++){
                var ang=i*360/108;var st=dusk?179:120;
                path(g,[vec(0,0,st,ang),vec(0,0,st+21+(i%6===0?66:0),ang)],false);
            }
            paint(g,milk,1.55);alpha(ray,49);
            var solar=orb(c,"Sun",sunX,sunY,dusk?290:159,milk);
            if(dusk){
                shade(solar,0,-145,0,145,"FFFECC","FFCC58");
                move(solar,[[0,[sunX,sunY]],[n-1,[sunX-35,sunY+137]]]);
                move(haze,[[0,[sunX,sunY]],[n-1,[sunX-35,sunY+137]]]);
                move(ray,[[0,[sunX,sunY]],[n-1,[sunX-35,sunY+137]]]);spin(ray,[[0,0],[n-1,16]]);
            }
            var wind=shape(c,"Banks of cloud");
            for(i=0;i<12;i++) {
                var x=910+random()*1190,y=183+i*30+random()*26,len=62+random()*207;
                if(Math.abs(x-sunX)<130&&Math.abs(y-sunY)<111)continue;
                g=group(wind);
                path(g,[[x,y],[x+.12*len,y-2],[x+.22*len,y-2],[x+.34*len,y-7],[x+.71*len,y-6],
                    [x+.84*len,y-3],[x+len,y-1],[x+.8*len,y+1]],true);paint(g,dusk?"FFF4BF":milk);
            }
            alpha(wind,dusk?38:70);move(wind,[[0,[36,0]],[n-1,[-98,0]]]);
            var horizon=dusk?784:703;
            var A=[[-200,681],[64,643],[198,671],[376,620],[507,650],[649,619],[846,562],[912,592],[1104,458],[1164,503],[1236,474],[1326,554],[1484,639],[1670,558],[1724,582],[1921,431],[2140,531]];
            if(!dusk)for(i=0;i<A.length;i++)A[i][1]-=23;
            ridge(c,"01   Peaks in the haze",A,dusk?"D97C67":"82AAEB",dusk?"FFC67D":"D4F4FB",horizon,10,13,n);
            ridge(c,"02   Granite",[
                [-220,439],[95,616],[224,672],[327,656],[376,706],[562,654],[703,671],[810,615],
                [984,526],[1082,574],[1169,547],[1284,649],[1405,688],[1527,662],[1626,581],
                [1756,463],[1795,490],[1834,437],[2110,309]],dusk?"955479":"4279DD",dusk?"FFAC65":"BDE6FA",horizon+4,12,28,n);
            var near= ridge(c,"03   Middle distance",[
                [-180,486],[27,522],[136,592],[341,643],[537,712],[663,669],[774,684],[1009,617],
                [1148,648],[1361,743],[1584,656],[1666,692],[1800,588],[2130,508]],dusk?"5B427B":"274FC8",null,horizon+4,7,48,n);
            var lake=poly(c,"Water",[[-5,horizon],[1925,horizon],[1925,1100],[-5,1100]],blue);
            shade(lake,960,horizon,960,H,dusk?"F99273":"90DAF4",dusk?"6546A4":"1D52C4");
            for(k=0;k<3;k++){
                var ripple=shape(c,"Glints   /   "+(k+1)),group1=group(ripple);
                for(i=0;i<47;i++){
                    var u=random(),t=horizon+u*286,ax=sunX-21+(random()-.5)*(170+423*u),width=(9+67*random())*(.67+u*1.3);
                    path(group1,[[ax,t],[ax+width*.45,t-1-u*1.5],[ax+width,t],[ax+width*.25,t+2+u*2]],true);
                }
                paint(group1,k===0?paper:k===1?(dusk?"FFC067":"C4FFFF"):(dusk?"F04424":"3A63C6"));
                alpha(ripple,65);
                move(ripple,[[0,[-k*10,0]],[n-1,[(k===1?70:-84),8*k]]]);
            }
            var left=ridge(c,"04   Pines",[
                [-151,596],[31,667],[355,746],[630,773],[755,809],[979,820],[1089,841],[1209,849],[1354,893],[1388,901]],"19397E",null,923,5,72,n);
            pines(left,832,1340,44,function(r){return 818+77*r;},function(r){return 142*(1-r)+25;},"19397E");
            var rgt=ridge(c,"05   East bank",[[1597,817],[1729,765],[1857,671],[2011,554],[2204,588]],dusk?"352A62":"122A69",null,826,7,93,n);
            pines(rgt,1640,1940,41,function(r){return 815-195*r;},function(r){return 32+130*r;},dusk?"352A62":"122A69");
            var front=ridge(c,"06   Shore",[
                [-300,662],[-70,735],[68,774],[240,801],[369,873],[614,905],[795,920],[996,970],[1220,1055],[1651,1121],[1932,993],[2200,921]],"101B47",null,1300,5,136,n);
            pines(front,-32,705,66,function(r){return 765+220*r;},function(r){return 181-148*r;},"101B47");
            if(dusk){
                bird(c,1640,241,73,477,n,6);bird(c,1742,193,52,435,n,3);bird(c,1787,280,59,449,n,0);
            }
            return c;
        }
        function brand(c,x,y,f,size) {
            var a=shape(c,"Sunfold   /   mark",x,y);
            var g=group(a),v=[[40,0]];
            for(var i=0;i<=32;i++)v.push(vec(0,0,40,-180+i*180/32));
            path(g,v,true);paint(g,red);
            g=group(a);path(g,[[-38,7],[38,7],[27,17],[-27,17]],true);paint(g,red);
            g=group(a);path(g,[[-26,23],[26,23],[10,33],[-10,33]],true);paint(g,red);
            a.transform.scale.setValue([size*100,size*100]);
            if(f>0)appear(a,f,17,0,18);
            var b=label(c,"Sunfold",x+57*size,y+18*size,74*size,ink,sans,330*size,-64);
            if(f>0)appear(b,f+2,17,0,24);
            return [a,b];
        }
        function ring(c,x,y,rad,n,col) {
            var tick=shape(c,"Minute marks",x,y),g=group(tick);
            for(var i=0;i<n;i++){
                var ang=i*360/n;
                path(g,[vec(0,0,rad,ang),vec(0,0,rad+(i%6===0?19:7),ang)],false);
            }
            paint(g,col,2.4);
            return tick;
        }
        function dial(c,x,y) {
            var night=orb(c,"Ephemeris",x,y,778,"152042");
            shade(night,0,-295,0,368,"11205A","335BDE");
            fade(night,[[50,0],[69,100,56]]);
            var halo=orb(c,"Atmosphere",x,y,713,"99BAF9",1.9);
            fade(halo,[[58,0],[75,51]]);
            var dotted=shape(c,"Sun track",x,y),g=group(dotted);
            for(var j=0;j<=48;j++){
                var ang=-180+j*3.75;
                path(g,[vec(0,0,216,ang),vec(0,0,216,ang+1.31)],false);
            }
            paint(g,"FFC767",3.5);
            draw(dotted,58,83);dotted.inPoint=58/FPS;
            var ta=label(c,"12",x,y-258,32,milk,mono,110,88,.5);
            var tb=label(c,"W",x+293,y+14,31,milk,mono,65,15,.5);
            var tc=label(c,"E",x-293,y+14,31,milk,mono,65,15,.5);
            fade(ta,[[58,0],[69,100]]);fade(tb,[[63,0],[78,100]]);fade(tc,[[63,0],[78,100]]);
            var horizon=line(c,"Horizon",[[x-255,y],[x+255,y]],milk,2.6);draw(horizon,61,80);
            var l=label(c,"WEST RIDGE",x,y+195,31,milk,mono,346,139,.5);appear(l,69,15,0,18);
            var ground=shape(c,"Altitude",x,y);g=group(ground);
            for(j=0;j<11;j++)path(g,[[-153+j*11,22+j*9],[153-j*11,22+j*9]],false);
            paint(g,"BACFFF",2);fade(ground,[[63,0],[79,46]]);
            var dot=orb(c,"Pin   /   follow this point",x,y-216,78,red);
            var rim=orb(c,"Hairline",x,y-216,102,milk,3);
            var points=[];
            for(j=0;j<=38;j++){
                var t=j/38;
                points.push([67+j,vec(x,y,216,-90+64.5*(1-Math.pow(1-t,3)))]);
            }
            move(dot,points);move(rim,points);zoom(dot,[[55,0],[69,104,67],[87,100,43]]);
            fade(rim,[[64,0],[76,100],[126,100],[139,0]]);
            return points[points.length-1][1];
        }
        function build(){
            var c=comp("Sunfold",N),poster=comp("02   Choose the time",168);
            var day=coast(false,168),dusk=coast(true,142);
            shade(bg(poster,paper),635,170,1880,1050,"FFFCED","EDE5CE",true);
            var x=1338,y=538;
            var a=setup(poster.layers.add(day),0,0);
            Exposure.aperture(poster,a,[[0,x,y,774,774,0],[53,x,y,774,774,0]],false);
            var ring1=ring(poster,x,y,409,144,ink);
            spin(ring1,[[0,-38,28],[43,-6,68],[57,-4,29],[98,42,72],[145,47]]);
            alpha(orb(poster,"Recessed edge",x,y,798,ink,2.1),63);
            var point=dial(poster,x,y);
            brand(poster,191,158,0,.9);
            var overline=label(poster,"PHOTO SHOOT  /  WEST RIDGE",154,345,30,ink,mono,690,110);
            var bar=line(poster,"Rule",[[157,382],[797,382]],ink,2);draw(bar,0,22);
            var plus1=plus(poster,799,382,ink);spin(plus1,[[0,-70],[18,0,55]]);
            var a1=label(poster,"Shoot at",144,596,201,ink,roman,716,-58);
            var a2=label(poster,"noon?",151,804,274,blue,italic,675,-55);
            move(a1,[[0,[130,604],34],[17,[144,596],64],[48,[144,596],31],[64,[144,458],19]]);
            appear(a2,5,20,-37,49);
            var stroke=sweep(poster,"Pencil stroke",151,846,517,red,21);
            fade(a1,[[49,100],[57,0]]);fade(a2,[[51,100],[60,0]]);fade(stroke,[[51,100],[59,0]]);
            var b=label(poster,"Golden hour",153,553,137,ink,roman,681,-47);
            appear(b,57,16,0,58);
            var value=label(poster,"18:42",141,803,302,blue,italic,706,-59);
            appear(value,71,21,0,57);
            sweep(poster,"Time selected",152,850,607,red,90);
            var card=c.layers.add(poster);card.name="01   Find the light";card.outPoint=168/FPS;
            var photo=Exposure.hold(c,dusk,127,142,262,0);photo.name="02   Enter the pin";
            var title=label(c,"See you",152,340,193,ink,roman,765,-60);
            appear(title,154,21,0,47);
            var hand=label(c,"at 18:42.",156,520,187,"20277A",italic,773,-56);appear(hand,169,21,-20,38);
            var strike=sweep(c,"On location",158,561,570,red,188);
            fade(title,[[215,100],[228,0]]);fade(hand,[[219,100],[231,0]]);fade(strike,[[217,100],[229,0]]);
            title.outPoint=hand.outPoint=strike.outPoint=232/FPS;
            var X=point[0],Y=point[1],D=Exposure.cover(c,X,Y,14);
            var iris=Exposure.aperture(c,photo,[
                [127,X,Y,0,0,0],[130,X,Y,38,38,0],[134,X,Y,78,78,0],[137,X,Y,101,101,0],
                [139,X,Y,152,152,0],[141,X,Y,292,292,0],[143,X,Y,610,610,0],
                [145,X,Y,1203,1203,0],[147,X,Y,2126,2126,0],[150,X,Y,D,D,0],
                [218,960,540,2800,2800,0],[223,960,540,2498,2498,0],[227,960,540,2255,2255,0],
                [230,960,540,2108,2108,0],[232,960,540,1744,1744,0],[234,956,540,1226,1226,0],
                [236,935,526,786,786,0],[238,876,509,463,463,0],[240,794,482,244,244,0],
                [242,735,469,150,150,0],[245,721,467,97,97,0],[249,721,467,0,0,0]]);
            iris.name="From the red locator into the view";
            var backing=shade(bg(c,paper),897,188,391,1090,"FFFDF1","EEE6D7",true);
            backing.moveToEnd();
            var lockup=brand(c,721,467,243,1.87);
            var strap=label(c,"Plan your next shoot.",960,666,84,ink,italic,912,-43,.5);appear(strap,252,18,0,33);
            grain(c,9);
            Studio.mark(c,0,"The question");Studio.mark(c,54,"Check the time");Studio.mark(c,81,"Golden hour");
            Studio.mark(c,127,"Follow the red pin");Studio.mark(c,142,"Last held exposure");
            Studio.mark(c,156,"The decision");Studio.mark(c,230,"Return through the aperture");Studio.mark(c,251,"Sunfold");
            c.time=0;c.workAreaStart=0;c.workAreaDuration=c.duration;
            return c;
        }
        return build();
    }
    app.beginUndoGroup("Sunfold   /   build editable example");
    var master;
    try {master=make();} catch (error) {app.endUndoGroup();throw error;}
    app.endUndoGroup();
    master.openInViewer();
}());
