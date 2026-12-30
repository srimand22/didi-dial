// Business help: price calculator (no AI needed) and "Ask Business Didi".

const bizLang = document.getElementById("bizLang");
const bizMessages = document.getElementById("bizMessages");

function addBizMessage(text, who) {
  const div = document.createElement("div");
  div.className = "msg " + who;
  div.textContent = text;   // textContent, so an answer can never inject HTML
  bizMessages.appendChild(div);
  bizMessages.scrollTop = bizMessages.scrollHeight;
  return div;
}

document.getElementById("priceForm").onsubmit = async event => {
  event.preventDefault();
  const result = document.getElementById("priceResult");
  const plan = await postJson("/api/business/price", {
    total_cost: Number(document.getElementById("totalCost").value),
    pieces: Number(document.getElementById("pieces").value),
    margin: Number(document.getElementById("margin").value || 0),
    lang: bizLang.value,
  });
  result.textContent = plan ? plan.message : "Please check the numbers and try again.";
  result.hidden = false;
};

document.getElementById("askForm").onsubmit = async event => {
  event.preventDefault();
  const input = document.getElementById("bizQuestion");
  const question = input.value.trim();
  if (!question) return;
  input.value = "";
  addBizMessage(question, "me");
  const typing = addBizMessage("Didi is typing…", "didi typing");
  const reply = await postJson("/api/business/ask", { question, lang: bizLang.value });
  typing.remove();
  addBizMessage(reply ? reply.answer : "Something went wrong. Please try again.", "didi");
};
