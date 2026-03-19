from pykube.objects import NamespacedAPIObject
from pykube.objects import ReplicatedMixin


class Stack(NamespacedAPIObject, ReplicatedMixin):
    """Support the Stack resource (https://github.com/zalando-incubator/stackset-controller)."""
    version = 'zalando.org/v1'
    endpoint = 'stacks'
    kind = 'Stack'

    def get_autoscaling_max_replicas(self):
        """Return the Stack's HPA maxReplicas property or None if no autoscaling is configured."""
        autoscaling = self.obj.get('spec', {}).get('autoscaling', {})
        return autoscaling.get('maxReplicas')

    @property
    def replicas(self):
        """Return the Stack's replicas property or 1 if not set."""
        return self.obj.get('spec', {}).get('replicas', 1)

    @replicas.setter
    def replicas(self, value):
        """Set the Stack's replicas property."""
        self.obj['spec']['replicas'] = value
