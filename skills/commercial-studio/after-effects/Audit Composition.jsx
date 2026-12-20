#target aftereffects
(function () {
#include "Studio.jsxinc"
#include "Audit.jsxinc"
    var c = app.project && app.project.activeItem;
    if (!(c instanceof CompItem)) { alert("Open the composition you want to inspect."); return; }
    var report = studioAudit(c);
    var ui = new Window("dialog","Composition audit");
    ui.orientation = "column"; ui.alignChildren = "fill";
    var pane = ui.add("edittext",undefined,report,{multiline:true,readonly:true,scrolling:true});
    pane.preferredSize = [735,420];
    ui.add("button", undefined,"Close",{name:"ok"});
    ui.show();
}());
