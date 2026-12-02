from rest_framework.decorators import api_view
from rest_framework.response import Response

from .hints import build


@api_view(['GET'])
def assistant(request):
    return Response(build(request.user))
