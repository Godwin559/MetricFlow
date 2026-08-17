import os
import json
import uuid
import requests
from dotenv import load_dotenv
# Load environment variables from .env
load_dotenv()
from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.utils.dateparse import parse_date, parse_datetime
from django.utils import timezone
from django.contrib import messages

from rest_framework import viewsets, status
from rest_framework.decorators import api_view
from rest_framework.response import Response

# Django Channels & WebSocket ഇമ്പോർട്ടുകൾ
from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer

from .models import Order, Store, UserAccessRequest
from .serializers import OrderSerializer

import google.generativeai as genai

def landing_page(request):
    return render(request, 'landing.html')


GEMINI_KEY = os.getenv("GEMINI_API_KEY")
genai.configure(api_key=GEMINI_KEY)

@csrf_exempt
def chat_advisor(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            user_question = data.get('question', '')

            model = genai.GenerativeModel("gemini-3.6-flash")
            
            system_context = """
            You are 'MetricFlow AI Advisor', an expert Multi-Category E-commerce and Retail Strategist.
            
            Business Profile:
            - Store Categories: Footwear, Clothing/Apparel, Electronics, and other general retail products.
            - Objective: Help the user analyze sales predictions, optimize inventory/production, and improve overall business growth across all these categories.
            
            Guidelines for your response:
            1. If the user asks about a specific category (e.g., Footwear, Clothing, Electronics), provide focused advice tailored to that industry.
            2. If the user asks a general question, offer strategy points that apply across their inventory.
            3. Keep the answers professional, concise, clear, and actionable (use bullet points where suitable).
            4. Suggest ways to boost sales, reduce dead stock, or improve targeted promotions.
            """

            full_prompt = f"{system_context}\n\nUser Question: {user_question}\nAdvisor Reply:"
            response = model.generate_content(full_prompt)
            
            return JsonResponse({'reply': response.text})
            
        except Exception as e:
            print(f"Gemini API Error: {e}")
            return JsonResponse({'reply': "Sorry, I'm having trouble connecting to the AI Advisor right now."}, status=500)
    
    return JsonResponse({'reply': 'Invalid request method'}, status=400)


# -------------------------------------------------------------
# Helper Function: സ്റ്റോർ കണക്റ്റഡ് ആണോ എന്ന് ചെക്ക് ചെയ്യാൻ
# -------------------------------------------------------------
def is_store_active():
    """ഡാറ്റാബേസിൽ ആക്റ്റീവ് ആയ സ്റ്റോർ ഉണ്ടോ എന്ന് പരിശോധിക്കുന്നു"""
    return Store.objects.filter(is_active=True).exists()


# -------------------------------------------------------------
# 0. Disconnect Store API
# -------------------------------------------------------------
@csrf_exempt
def disconnect_store(request):
    if request.method == 'POST':
        Store.objects.all().update(is_active=False)
        return JsonResponse({
            'status': 'success',
            'message': 'Store disconnected successfully and database updated!'
        })
    return JsonResponse({'status': 'error', 'message': 'Invalid request method'}, status=400)


# ------------------------------------------------------------------
# 1. New Login & Request Approval Views
# ------------------------------------------------------------------
def login_page(request):
    return render(request, 'login.html')

def submit_request(request):
    if request.method == 'POST':
        website_val = request.POST.get('website')
        gmail_val = request.POST.get('gmail')
        password_val = request.POST.get('password')

        # ഒരേ Gmail അല്ലെങ്കിൽ Website ഉണ്ടോ എന്ന് ചെക്ക് ചെയ്യുന്നു
        existing_req = UserAccessRequest.objects.filter(gmail=gmail_val).first()
        if existing_req:
            messages.warning(request, "A request with this Gmail address already exists!")
            return redirect('login_page')

        # പുതിയ റിക്വസ്റ്റ് സേവ് ചെയ്യുന്നു
        UserAccessRequest.objects.create(
            website_name=website_val,
            gmail=gmail_val,
            password=password_val,
            status='Pending'
        )
        messages.success(request, "Request submitted successfully! Please wait for Admin approval.")
        return redirect('login_page')

def admin_login_check(request):
    if request.method == 'POST':
        user = request.POST.get('username')
        passw = request.POST.get('password')
        
        if user == 'admin' and passw == 'admin123':
            request.session['is_admin'] = True
            return redirect('admin_dashboard')
        else:
            messages.error(request, 'Invalid Admin Credentials!')
            return redirect('login_page')

def user_login_check(request):
    if request.method == 'POST':
        website_val = request.POST.get('website')
        password_val = request.POST.get('password')

        # 'website' ന് പകരം മോഡലിലെ ഫീൽഡ് പേരായ 'website_name' ഉപയോഗിച്ചു
        req_user = UserAccessRequest.objects.filter(website_name=website_val, password=password_val).first()

        if req_user:
            if req_user.status == 'Approved':
                request.session['user_website'] = req_user.website_name
                messages.success(request, f"Welcome {req_user.website_name}!")
                return redirect('dashboard_page')
            elif req_user.status == 'Pending':
                messages.warning(request, "Your access request is still Pending approval from Admin.")
            else:
                messages.error(request, "Your access request has been Rejected by Admin.")
        else:
            messages.error(request, "Invalid Website Name or Password. Please try again.")

    return redirect('login_page')

def admin_dashboard(request):
    requests_list = UserAccessRequest.objects.all().order_by('-created_at')
    return render(request, 'admin_dashboard.html', {'requests': requests_list})

def approve_request(request, req_id):
    req_obj = get_object_or_404(UserAccessRequest, id=req_id)
    req_obj.status = 'Approved'
    req_obj.save()
    messages.success(request, f"Request for {req_obj.website_name} has been Approved!")
    return redirect('admin_dashboard')

def reject_request(request, req_id):
    req_obj = get_object_or_404(UserAccessRequest, id=req_id)
    req_obj.status = 'Rejected'
    req_obj.save()
    messages.warning(request, f"Request for {req_obj.website_name} has been Rejected.")
    return redirect('admin_dashboard')
def dashboard_page(request):
    return render(request, 'dashboard.html')

def delete_request(request, req_id):
    req_obj = get_object_or_404(UserAccessRequest, id=req_id)
    req_obj.delete()  # ഡാറ്റാബേസിൽ നിന്ന് പൂർണ്ണമായി ഡിലീറ്റ് ചെയ്യുന്നു
    messages.error(request, f"Request for {req_obj.website_name} has been deleted permanently.")
    return redirect('admin_dashboard')
# -------------------------------------------------------------
# 2. Get Dashboard Data
# -------------------------------------------------------------
@api_view(['GET'])
def get_dashboard_data(request):
    start_date_raw = request.GET.get('start_date')
    end_date_raw = request.GET.get('end_date')
    
    frontend_connected = request.GET.get('store_connected', 'false').lower() == 'true'
    backend_connected = is_store_active()

    if not (frontend_connected and backend_connected):
        return Response({
            'total_sales': 0,
            'total_orders': 0,
            'latest_order': "No Store Connected",
            'orders': []
        })

    orders = Order.objects.all().order_by('-id')

    # 🟢 ഡേറ്റ് ഫിൽട്ടറിംഗ് ബാക്കെൻഡിൽ
    if start_date_raw and end_date_raw:
        try:
            start_date = parse_date(start_date_raw)
            end_date = parse_date(end_date_raw)
            if start_date and end_date:
                orders = orders.filter(created_at__date__gte=start_date, created_at__date__lte=end_date)
        except Exception as e:
            print("Date filter error:", e)

    total_sales = sum(order.amount for order in orders)
    total_orders = orders.count()

    latest_order = orders.first() if orders.exists() else None
    latest_order_text = f"{latest_order.product_name} (₹{latest_order.amount})" if latest_order else "No Orders"

    # 🟢 created_at തീയതി കൃത്യമായ ഫോർമാറ്റിൽ അയക്കുന്നു
    orders_data = []
    for o in orders:
        orders_data.append({
            'order_id': o.order_id,
            'product_name': o.product_name,
            'category': o.category,
            'amount': o.amount,
            'created_at': o.created_at.strftime('%Y-%m-%d %H:%M:%S') if o.created_at else ''
        })

    return Response({
        'total_sales': round(total_sales, 2),
        'total_orders': total_orders,
        'latest_order': latest_order_text,
        'orders': orders_data
    })


# -------------------------------------------------------------
# 3. Dynamic AI Prediction
# -------------------------------------------------------------
@api_view(['GET'])
def predict_sales_view(request):
    frontend_connected = request.GET.get('store_connected', 'false').lower() == 'true'
    store_connected = is_store_active() and frontend_connected

    if not store_connected:
        return Response({
            'total_next_week_prediction': 0.0,
            'categories': {
                "Home Appliances": 0.0,
                "Electronics": 0.0,
                "Clothes": 0.0,
                "Footwear": 0.0
            }
        })

    orders = Order.objects.all()
    total_sales = sum(o.amount for o in orders)

    if total_sales > 0:
        predicted_total = round(total_sales * 1.18, 2)
    else:
        predicted_total = 0.0

    categories_data = {
        "Home Appliances": round(predicted_total * 0.35, 2),
        "Electronics": round(predicted_total * 0.40, 2),
        "Clothes": round(predicted_total * 0.15, 2),
        "Footwear": round(predicted_total * 0.10, 2)
    }

    return Response({
        'total_next_week_prediction': predicted_total,
        'categories': categories_data
    })


# -------------------------------------------------------------
# 4. Store Integration & Syncing (Fix: Sync Created At Date)
# -------------------------------------------------------------
@csrf_exempt
def connect_store_api(request):
    if request.method == 'POST':
        democart_url = "http://127.0.0.1:8080/api/fetch-orders/"
        
        try:
            response = requests.get(democart_url, timeout=5)
            if response.status_code == 200:
                data = response.json()
                orders_list = data.get('orders', [])

                Order.objects.all().delete()

                for item in orders_list:
                    # 🟢 Democart-ൽ നിന്നുള്ള ഒറിജിനൽ created_at തീയതി ഇവിടേക്ക് മാറ്റുന്നു
                    raw_date = item.get('created_at')
                    parsed_dt = parse_datetime(raw_date) if raw_date else None

                    order_obj = Order(
                        order_id=f"ORD-SYNC-{item['id']}",
                        product_name=item['product_name'],
                        category=item['category'],
                        amount=item['amount']
                    )
                    
                    if parsed_dt:
                        order_obj.created_at = parsed_dt
                    
                    order_obj.save()

                data_post = json.loads(request.body) if request.body else {}
                store_name = data_post.get('store_name', 'Democart')
                
                Store.objects.update_or_create(
                    store_name=store_name,
                    defaults={'is_active': True}
                )

                return JsonResponse({
                    'status': 'success',
                    'message': f'Connected and synced {len(orders_list)} orders from Democart!'
                })
            else:
                return JsonResponse({'status': 'error', 'message': 'Could not fetch data from Democart!'}, status=400)
                
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': f'Democart Server is offline: {str(e)}'}, status=500)

    return JsonResponse({'status': 'error', 'message': 'Invalid Method'}, status=405)


@csrf_exempt
def receive_order_api(request):
    if request.method == 'POST':
        try:
            if not is_store_active():
                print("⚠️ Store is NOT connected. Live order rejected!")
                return JsonResponse({
                    "status": "Ignored", 
                    "message": "Store is not connected to MetricFlow yet."
                }, status=200)

            data = json.loads(request.body)
            
            raw_date = data.get('created_at')
            parsed_dt = parse_datetime(raw_date) if raw_date else None

            new_order = Order(
                order_id=data.get('order_id', 'ORD-000'),
                product_name=data.get('product_name', 'Unknown'),
                category=data.get('category', 'General'),
                amount=data.get('amount', 0)
            )
            
            if parsed_dt:
                new_order.created_at = parsed_dt
                
            new_order.save()
            
            channel_layer = get_channel_layer()
            if channel_layer:
                async_to_sync(channel_layer.group_send)(
                    "dashboard_group",
                    {
                        "type": "send_order_update",
                        "data": {
                            "action": "new_order",
                            "order_id": new_order.order_id,
                            "product_name": new_order.product_name,
                            "category": new_order.category,
                            "amount": new_order.amount,
                            "created_at": new_order.created_at.isoformat() if new_order.created_at else None
                        }
                    }
                )
            
            print("🟢 Live Order received & WebSocket update triggered!")
            return JsonResponse({"status": "Success", "message": "Order saved & Broadcasted"}, status=201)

        except Exception as e:
            print("🔴 Error receiving order:", str(e))
            return JsonResponse({"status": "Error", "message": str(e)}, status=400)
            
    return JsonResponse({"status": "Error"}, status=405)


# -------------------------------------------------------------
# 5. Orders API Endpoint
# -------------------------------------------------------------
@api_view(['GET', 'POST'])
def order_list_create(request):
    if request.method == 'GET':
        orders = Order.objects.all().order_by('-created_at')
        serializer = OrderSerializer(orders, many=True)
        return Response(serializer.data)

    elif request.method == 'POST':
        if not is_store_active():
            print("⚠️ Store NOT Connected! Incoming order rejected from /api/orders/")
            return Response({
                "status": "Ignored",
                "message": "Store is not connected to MetricFlow. Order rejected."
            }, status=status.HTTP_200_OK)

        serializer = OrderSerializer(data=request.data)
        if serializer.is_valid():
            new_order = serializer.save()

            channel_layer = get_channel_layer()
            if channel_layer:
                async_to_sync(channel_layer.group_send)(
                    "dashboard_group",
                    {
                        "type": "send_order_update",
                        "data": {
                            "action": "new_order",
                            "order_id": new_order.order_id,
                            "product_name": new_order.product_name,
                            "category": new_order.category,
                            "amount": new_order.amount,
                            "created_at": new_order.created_at.isoformat() if new_order.created_at else None
                        }
                    }
                )

            return Response(serializer.data, status=status.HTTP_201_CREATED)
        else:
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)