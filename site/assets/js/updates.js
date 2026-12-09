/* Tax updates box: hides each item on the day it passes 120 days from its review, and hides the
   box when no item is current. The live site drops stale items without a new publish; the gate
   then fails until the item is removed from src/data/updates.json. Nothing is sent anywhere. */
(function(){
  var box = document.getElementById("updates");
  if (!box) return;
  var d = new Date();
  var today = d.getFullYear() + "-" + String(d.getMonth() + 1).padStart(2, "0") + "-" + String(d.getDate()).padStart(2, "0");
  var shown = 0;
  Array.prototype.forEach.call(box.querySelectorAll("[data-expires]"), function(li){
    var gone = li.getAttribute("data-expires") < today;
    li.hidden = gone;
    if (!gone) shown++;
  });
  box.hidden = shown === 0;
})();
