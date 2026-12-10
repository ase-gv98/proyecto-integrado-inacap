"""Read-only WordPress metrics; credentials never leave Django."""
import base64
import json
import os
from datetime import date, timedelta
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, build_opener, HTTPRedirectHandler
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response
from oirs.models import Usuario
from django.utils.html import strip_tags
from html import unescape


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


class ComunicacionesView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        if Usuario.objects.filter(email__iexact=request.user.username, rol='COMUNICACIONES').count() != 1:
            raise PermissionDenied()
        base = os.getenv('WP_BASE_URL', '').rstrip('/')
        user = os.getenv('WP_API_USER', '')
        password = os.getenv('WP_API_PASSWORD', '')
        url = urlsplit(base)
        if url.scheme not in ('http', 'https') or not url.hostname or url.username or url.password or url.query or url.fragment:
            return Response({'estado': 'no_configurado'})
        authenticated = bool(user and password and url.scheme == 'https')
        headers = {'Accept': 'application/json'}
        if authenticated:
            headers['Authorization'] = 'Basic ' + base64.b64encode(f'{user}:{password}'.encode()).decode()
        opener = build_opener(NoRedirect())
        def fetch(**params):
            query = urlencode({'rest_route': '/wp/v2/posts', **params})
            with opener.open(Request(base + '/?' + query, headers=headers), timeout=4) as response:
                rows = json.loads(response.read(2_000_000))
                if not isinstance(rows, list):
                    raise ValueError('Invalid response')
                return int(response.headers['X-WP-Total']), rows
        def count(status, **params):
            return fetch(status=status, per_page=1, _fields='id', **params)[0]
        today = date.today()
        first = today.replace(day=1)
        period = request.query_params.get('periodo', 'all')
        filters = {} if period == 'all' else {'after': (first if period == 'month' else first.replace(month=1)).isoformat() + 'T00:00:00'}
        try:
            published = count('publish', **filters)
            _, recent = fetch(status='publish', per_page=6, _fields='id,title,date,status', **filters)
        except Exception:
            return Response({'estado': 'sin_conexion'})
        draft = scheduled = None
        if authenticated:
            try:
                draft = count('draft', **filters)
                scheduled = count('future', **filters)
                _, recent = fetch(status='publish,draft,future', per_page=6, _fields='id,title,date,status', **filters)
            except Exception:
                draft = scheduled = None
        trend = []
        try:
            months = [first]
            for _ in range(5):
                months.append((months[-1] - timedelta(days=1)).replace(day=1))
            for month in reversed(months):
                end = (month.replace(day=28) + timedelta(days=4)).replace(day=1)
                trend.append({'label': month.strftime('%Y-%m'), 'total': count('publish', after=month.isoformat()+'T00:00:00', before=(end-timedelta(days=1)).isoformat()+'T23:59:59')})
        except Exception:
            trend = []
        return Response({'estado': 'conectado', 'publicadas': published, 'borradores': draft, 'programadas': scheduled,
                         'total': published + draft + scheduled if draft is not None and scheduled is not None else None,
                         'evolucion': trend, 'recientes': [{'id': p['id'], 'titulo': unescape(strip_tags(p.get('title', {}).get('rendered', ''))), 'fecha': p.get('date'), 'estado': p.get('status')} for p in recent]})
