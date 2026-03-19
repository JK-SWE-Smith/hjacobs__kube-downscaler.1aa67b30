from pykube.objects import NamespacedAPIObject
from pykube.objects import ReplicatedMixin


class Stack(NamespacedAPIObject, ReplicatedMixin):

    """Support the Stack resource (https://github.com/zalando-incubator/stackset-controller)."""

    version = "zalando.org/v1"
    endpoint = "stacks"
    kind = "Stack"

    def get_autoscaling_max_replicas(self):
        """Return the Stack's HPA maxReplicas property or None if no autoscaling is configured."""
        spec = self.obj["spec"]
        if "autoscaler" in spec:
            return int(spec["autoscaler"].get("maxReplicas", 0))
        elif "horizontalPodAutoscaler" in spec:
            return int(spec["horizontalPodAutoscaler"].get("maxReplicas", 0))
        return None

    @property
    def replicas(self):
        replicas = self.obj["spec"].get("replicas")
        if replicas is not None:
            return replicas
        else:
            return self.get_autoscaling_max_replicas()

    @replicas.setter
    def replicas(self, value):
        max_replicas = self.get_autoscaling_max_replicas()
        if max_replicas is not None:
            if value != max_replicas:
                if "replicas" in self.obj["spec"]:
                    self.obj["spec"]["replicas"] = None
            else:
                self.obj["spec"]["replicas"] = value
        else:
            self.obj["spec"]["replicas"] = value
