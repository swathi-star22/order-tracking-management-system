
let customers=[], orders=[], order_items=[], shipments=[];

async function fetchData() {
    customers = await (await fetch('/api/customers')).json();
    orders = await (await fetch('/api/orders')).json();
    order_items = await (await fetch('/api/order_items')).json();
    shipments = await (await fetch('/api/shipments')).json();

    populateCustomers();
    if(customers.length) showCustomerOrders(customers[0].customer_id);
}

function populateCustomers(){
    const customerList = document.getElementById('customerList');
    customerList.innerHTML='';
    customers.forEach(c=>{
        const li=document.createElement('li');
        li.textContent=c.customer_name;
        li.onclick=()=>showCustomerOrders(c.customer_id);
        customerList.appendChild(li);
    });
}
function showCustomerOrders(customerId){
    const custOrders = orders.filter(o=>o.customer_id===customerId);
    const tbody = document.querySelector('#ordersTable tbody');
    tbody.innerHTML='';
    custOrders.forEach(o=>{
        const tr=document.createElement('tr');
        tr.innerHTML=`<td>${o.order_id}</td>
                        <td>${customers.find(c=>c.customer_id===o.customer_id).customer_name}</td>
                        <td>${o.order_date}</td>
                        <td>${o.total_amount}</td>
                        <td>${o.order_status}</td>`;
        tr.onclick=()=>showOrderDetails(o.order_id);
        tbody.appendChild(tr);
    });
    if(custOrders.length) showOrderDetails(custOrders[0].order_id);
}

function showOrderDetails(orderId){
    const items = order_items.filter(oi=>oi.order_id===orderId);
    const tbodyItems = document.querySelector('#orderItemsTable tbody');
    tbodyItems.innerHTML='';
    items.forEach(i=>{
        const tr=document.createElement('tr');
        tr.innerHTML=`<td>${i.order_item_id}</td>
                        <td>${i.product_name}</td>
                        <td>${i.quantity}</td>`;
        tbodyItems.appendChild(tr);
    });

    const shipment = shipments.find(s=>s.order_id===orderId) || {};
    const tbodyShip = document.querySelector('#shipmentDeliveryTable tbody');
    tbodyShip.innerHTML='';
    const tr=document.createElement('tr');
    tr.innerHTML=`<td>${shipment.shipment_id || ''}</td>
                  <td>${shipment.courier_name || ''}</td>
                  <td>${shipment.tracking_number || ''}</td>
                  <td>${shipment.shipment_date || ''}</td>
                  <td>${shipment.expected_delivery || ''}</td>
                  <td>${shipment.current_status || ''}</td>
                  <td>${shipment.status_date || ''}</td>`;
    tbodyShip.appendChild(tr);
}

window.onload = fetchData;
