Info
####

This dataset contains information about the connections between software components. Some definitions:
 - A component is a single repository of software.
 - A method is a functionality or endpoint of a given component. All the methods belonging to the same component must be on the same architecture.


Dataset Specs
#############

Edges
-----
invoker: id of the invoker method.
invoked: id of the invoked method.
avg_time (TBD): average latency of the invoke.

Paths
-----
full_path: critical path. A path is defined by a list of tuples of (invoker, invoked) sorted increasingly in time. -1 is a NA

Nodes
-----
node: id of the method.
architecture: original architecture of the method. Either on-prem or cloud.
component: id of the component 


Other info
##########

Max latency allowed per critical path: 150ms
Min number of components to migrate at once: 1
Max number of components to migrate at once: 5
Extra latency added my changing architecture: 30ms
