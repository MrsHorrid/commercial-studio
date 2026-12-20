#target aftereffects
(function(){
    #include "Studio.jsxinc"
    #include "Motion.jsxinc"
    if(!app.project||app.project.selection.length!==2){alert("Select two square-pixel footage items or precomps in the Project panel.");return;}
    var sel=app.project.selection,a=sel[0],b=sel[1];
    if(!a.hasVideo||!b.hasVideo){alert("Choose two visuals.");return;}
    var w=new Window("dialog","Match two landmarks");
    w.alignChildren="fill";
    var order=w.add("checkbox",undefined,"Play B before A");
    function field(label,txt){
        var g=w.add("group");
        g.add("statictext",undefined,label).preferredSize.width=210;
        var entry=g.add("edittext",undefined,txt);entry.characters=25;
        return entry;
    }
    function point(src,name){
        w.add("statictext",undefined,name+"    "+src.name.substr(0,45)+"    "+src.width+" × "+src.height);
        return field("Source x, y, span (px)",[src.width/2,src.height/2,Math.round(src.width*.20)].join(", "));
    }
    var pa=point(a,"A"),pb=point(b,"B");
    var off=field("A, B offsets (seconds)","0, 0");
    var dim=field("Width, height, fps","1920, 1080, 30");
    var len=field("Outgoing, incoming (frames)","18, 22");
    var start=field("Start x, y, span (px)","820, 540, 490");
    var seam=field("Seam x, y, span (px)","960, 540, 540");
    var speed=field("Seam Δx, Δy, Δspan (px/frame)","9, 0, 5");
    var finish=field("Finish x, y, span (px)","1040, 540, 630");
    var inset=w.add("checkbox",undefined,"Allow uncovered edges for an inset");
    var bar=w.add("group");bar.alignment="right";
    bar.add("button",undefined,"Cancel",{name:"cancel"});
    bar.add("button",undefined,"Build new comp",{name:"ok"});
    if(w.show()!==1)return;
    function parse(f,n){
        var x=f.text.split(","),i;
        if(x.length!==n)throw Error("Use "+n+" comma-separated numbers for "+f.text);
        for(i=0;i<n;i++){
            if(!/\S/.test(x[i])||!isFinite(Number(x[i])))throw Error("Check numbers in "+f.text);
            x[i]=Number(x[i]);
        }
        return x;
    }
    app.beginUndoGroup("Match two landmarks");
    try{
        var d=parse(dim,3),n=parse(len,2),ofs=parse(off,2),
            first={source:a,key:parse(pa,3),offset:ofs[0]},last={source:b,key:parse(pb,3),offset:ofs[1]};
        var comp=StudioMotion.bridge(order.value?last:first,order.value?first:last,
             {w:d[0],h:d[1],fps:d[2],n:n[0]+n[1],cut:n[0],from:parse(start,3),seam:parse(seam,3),
              speed:parse(speed,3),to:parse(finish,3),guard:inset.value?false:2});
        comp.openInViewer();
    }catch(e){alert(String(e)+"\nIf a partial comp was created, undo Match two landmarks.");}
    finally{app.endUndoGroup();}
}());
