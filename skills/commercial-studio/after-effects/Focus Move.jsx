#target aftereffects
(function () {
#include "Studio.jsxinc"
    var selected = app.project && app.project.selection;
    if (!selected || selected.length !== 1 || !(selected[0] instanceof FootageItem) ||
        !selected[0].hasVideo || selected[0].footageMissing || selected[0].pixelAspect !== 1) {
        alert("Select one linked, square-pixel video or still in the Project panel.");
        return;
    }
    var src = selected[0], still = src.mainSource.isStill;
    var fps = still ? 30 : src.frameRate;
    if (!isFinite(fps) || fps < 1 || fps > 99) {
        alert("Choose footage between 1 and 99 fps.");
        return;
    }
    var maxFrames = Math.floor((still ? 10800 : Math.min(src.duration, 10800)) * fps + 0.00001);
    if (maxFrames < 2) { alert("The shot must last at least two frames."); return; }
    var duration = Math.min(maxFrames, Math.round(fps * 3));
    var ui = new Window("dialog", "Focus move");
    ui.orientation = "column"; ui.alignChildren = "fill";
    ui.add("statictext", undefined, src.name.substr(0,46) + "    " + src.width + " x " + src.height +
        "    " + fps.toFixed(3) + " fps");
    ui.add("statictext", undefined, "Create a new comp from frame zero. Source audio starts muted.");
    var formats = [[1920,1080],[1080,1920],[1080,1350],[1080,1080]];
    var format = ui.add("dropdownlist", undefined,
        ["16:9    1920 x 1080","9:16    1080 x 1920","4:5    1080 x 1350","1:1    1080 x 1080"]);
    format.selection = 0;
    function field(name, value) {
        var g = ui.add("group"); g.alignChildren = ["left","center"];
        var label = g.add("statictext", undefined, name); label.preferredSize.width = 202;
        var entry = g.add("edittext", undefined, String(value)); entry.characters = 15;
        return entry;
    }
    var len = field("Frames including hold", duration);
    var land = field("Landing frame, zero-based", Math.max(1, Math.floor(duration * .57)));
    var point = field("Source subject X, Y (%)", "50, 50");
    var target = field("Target in frame X, Y (%)", "50, 50");
    var zoom = field("End zoom relative to cover", "1.20");
    var copy = field("Optional headline", ""); copy.characters = 24;
    var buttons = ui.add("group"); buttons.alignment = "right";
    buttons.add("button", undefined, "Cancel", {name:"cancel"});
    buttons.add("button", undefined, "Create comp", {name:"ok"});
    function percent(s) {
        var v = s.split(",");
        if (v.length !== 2 || !/\S/.test(v[0]) || !/\S/.test(v[1])) throw Error("Use an X, Y pair such as 35, 50.");
        return [Number(v[0])/100,Number(v[1])/100];
    }
    if (ui.show() !== 1) return;
    if (!format.selection) { alert("Choose a destination format."); return; }
    var wh = formats[format.selection.index], n = Number(len.text), f = Number(land.text);
    var subject, aim, z = Number(zoom.text), finish;
    try {
        if (!(n === Math.floor(n) && n >= 2 && n <= maxFrames))
            throw Error("Use 2 to " + maxFrames + " whole frames for this shot.");
        if (!(f === Math.floor(f) && f > 0 && f < n))
            throw Error("Use a landing frame between 1 and " + (n - 1) + ".");
        subject = percent(point.text); aim = percent(target.text);
        finish = Studio.fit(src.width, src.height, wh[0], wh[1], subject, aim, z, 2);
        if (finish.scale > 32000) throw Error("Scale exceeds the available transform range.");
    } catch (e) { alert(String(e)); return; }
    app.beginUndoGroup("Create focus move");
    try {
        var c = app.project.items.addComp("Focus - " + src.name.substr(0,70), wh[0], wh[1], 1, n / fps, fps);
        Studio.place(c, src, subject, aim, z, f, /\S/.test(copy.text) ? copy.text : "");
        if (src.hasAudio) c.layer(c.numLayers).audioEnabled = false;
        c.time = f * c.frameDuration;
        c.openInViewer();
        if (Math.abs(finish.actual[0] - aim[0]) * wh[0] > 1 || Math.abs(finish.actual[1] - aim[1]) * wh[1] > 1)
            alert("To keep the frame filled, the subject landed " + (finish.actual[0]*100).toFixed(1) +
                "% across and " + (finish.actual[1]*100).toFixed(1) + "% down. See the landing marker.");
    } catch (err) {
        alert("Focus move stopped. " + String(err) + "\nIf a partial comp was created, undo Create focus move.");
    } finally { app.endUndoGroup(); }
}());
