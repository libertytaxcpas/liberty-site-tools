// Due date filter for /pros/due-dates-2027/. Reads only the page; sends nothing.
(function () {
  var boxes = document.querySelectorAll("#groups input");
  var upcoming = document.getElementById("upcoming");
  var rows = document.querySelectorAll("#dd tbody tr");
  var empty = document.getElementById("ddEmpty");
  var t = new Date();
  var today = t.getFullYear() + "-" + String(t.getMonth() + 1).padStart(2, "0") + "-" + String(t.getDate()).padStart(2, "0");
  function run() {
    var on = {};
    boxes.forEach(function (b) { on[b.value] = b.checked; });
    var shown = 0;
    rows.forEach(function (r) {
      var g = r.getAttribute("data-g").split(" ");
      var ok = g.some(function (x) { return on[x]; });
      if (upcoming.checked && r.getAttribute("data-d") < today) ok = false;
      r.hidden = !ok;
      if (ok) shown++;
    });
    empty.hidden = shown > 0;
  }
  boxes.forEach(function (b) { b.addEventListener("change", run); });
  upcoming.addEventListener("change", run);
  run();
})();
