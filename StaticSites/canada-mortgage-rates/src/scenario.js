/* Scenario inputs never overwrite the historical month-by-month comparison. */
(()=>{
 const row=MortgageCosts.observations(DATA).at(-1);
 const money=v=>'$'+Math.round(v).toLocaleString('en-CA');
 $('scenario-price').value=row.price;$('scenario-rate').value=row.rate;
 $('scenario-preset').textContent='Starting preset: '+row.period+' benchmark and observed mortgage rate · CAD';
 function update(){
  const price=Number($('scenario-price').value),rate=Number($('scenario-rate').value),down=Number($('scenario-down').value),years=Number($('scenario-years').value);
  $('scenario-offer').disabled=years>25;
  const valid=$('scenario-price').value!==''&&$('scenario-rate').value!==''&&price>=100000&&price<=5000000&&rate>=0&&rate<=25;
  $('scenario-error').hidden=valid;
  if(!valid){$('scenario-error').textContent='Enter a price between $100,000 and $5,000,000 and a rate from 0% to 25%.';$('scenario-payment').textContent='—';$('scenario-loan').textContent='';return;}
  $('scenario-payment').textContent=money(MortgageCosts.monthlyPayment(price,rate,down,years))+'/month';
  $('scenario-loan').textContent=money(price*(1-down/100))+' principal · '+down+'% down · '+years+' years';
 }
 for(const id of ['scenario-price','scenario-rate','scenario-down','scenario-years'])$(id).addEventListener('input',update);
 $('scenario-observed').onclick=()=>{$('scenario-rate').value=row.rate;update();};
 $('scenario-offer').onclick=()=>{$('scenario-rate').value=CONTEXT.offer.fixed;update();};
 update();
})();
