/* IRS notice finder: narrows the list as the visitor types. Nothing typed leaves the page. */
(function(){
  var box = document.getElementById("find");
  if (!box) return;
  var items = Array.prototype.slice.call(document.querySelectorAll("[data-key]"));
  var groups = Array.prototype.slice.call(document.querySelectorAll(".group"));
  var none = document.getElementById("nomatch");
  var count = document.getElementById("findcount");
  function norm(s){ return String(s || "").toLowerCase().replace(/[^a-z0-9]/g, ""); }
  function run(){
    var q = norm(box.value), shown = 0;
    items.forEach(function(li){
      var hit = !q || li.getAttribute("data-key").indexOf(q) > -1;
      li.classList.toggle("none", !hit);
      if (hit) shown++;
    });
    groups.forEach(function(g){
      g.classList.toggle("none", !g.querySelector("[data-key]:not(.none)"));
    });
    none.classList.toggle("none", shown > 0);
    count.textContent = q ? (shown === 1 ? "1 notice matches" : shown + " notices match") : "";
  }
  box.addEventListener("input", run);
  /* The hub's search sends unmatched text here as #q=... */
  var m = location.hash.match(/^#q=(.+)$/);
  if (m) { try { box.value = decodeURIComponent(m[1]); } catch (e) {} }
  run();
})();
