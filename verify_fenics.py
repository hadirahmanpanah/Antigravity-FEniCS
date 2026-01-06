import dolfinx
from mpi4py import MPI
import numpy as np

# 1. Version Check
print(f"DOLFINx version: {dolfinx.__version__}")
print(f"MPI Rank: {MPI.COMM_WORLD.Get_rank()}")

# 2. Mesh Generation Test (Mechanical Engineering Baseline)
from dolfinx.mesh import create_box, CellType
mesh = create_box(MPI.COMM_WORLD, [np.array([0,0,0]), np.array([1,1,1])], [10,10,10], CellType.hexahedron)
print(f"Mesh created with {mesh.topology.index_map(3).size_local} cells.")

# 3. Physics Solve (Minimal Poisson)
# This tests the entire stack: Mesh -> Assembler -> PETSc Solver
from dolfinx import fem
import ufl
from dolfinx.fem.petsc import LinearProblem

# Define Function Space
V = fem.functionspace(mesh, ("Lagrange", 1))

# Define Boundary Condition (u=0 on all boundaries)
u_D = fem.Function(V)
u_D.x.set(0.0)
fdim = mesh.topology.dim - 1
boundary_facets = dolfinx.mesh.locate_entities_boundary(
    mesh, fdim, lambda x: np.full(x.shape[1], True, dtype=bool))
bc = fem.dirichletbc(u_D, fem.locate_dofs_topological(V, fdim, boundary_facets))

# Define Variational Problem
u = ufl.TrialFunction(V)
v = ufl.TestFunction(V)
f = fem.Constant(mesh, dolfinx.default_scalar_type(1.0))
a = ufl.dot(ufl.grad(u), ufl.grad(v)) * ufl.dx
L = f * v * ufl.dx

# Solve
problem = LinearProblem(a, L, bcs=[bc], petsc_options={"ksp_type": "preonly", "pc_type": "lu"})
uh = problem.solve()

print(f"Physics Solved! Norm of solution: {uh.x.norm():.5f}")
print("System is fully operational.")
