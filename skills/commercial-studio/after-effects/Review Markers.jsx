#target aftereffects
(function(){
#include "Studio.jsxinc"
#include "Markers.jsxinc"
    var src=app.project && app.project.activeItem;
    if(!(src instanceof CompItem)){alert("Open the master composition first.");return;}
    var f=File.openDialog("Choose a Commercial Studio markers.tsv file","*.tsv");
    if(!f)return;
    var data;
    try{data=studioReadMarkers(f,src)}catch(e){alert(String(e));return;}
    if(!confirm(data.name+"\n"+data.rows.length+" markers on a new review comp around "+src.name+"?"))return;
    app.beginUndoGroup("Add review comp");
    try{studioReviewComp(app.project,src,data).openInViewer()}
    catch(e){alert(String(e)+"\nUndo Add review comp if needed.")}
    finally{app.endUndoGroup()}
}());
