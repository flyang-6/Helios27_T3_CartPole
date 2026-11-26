"""Generate the Webots world files for every experiment from one template.

Scene (modern Webots/ENU axes: X right, Y into the screen, Z up)
------------------------------------------------------------------
* the cart rides on a horizontal linear slide (SliderJoint along X).  A slide
  instead of two driven wheels removes wheel slip from the plant, so the
  simulated dynamics match docs/02_model.md exactly.  The visual body is a
  cart-shaped box so the scene still reads as a cart.
* a uniform rod is attached to the cart by a passive hinge about the Y axis,
  so it swings in the X-Z plane and "0 deg" is upright.
* the actuator is a LinearMotor in force mode; the controller sees the slide
  position, the hinge angle and the rod's angular rate (Gyro about Y).

Everything else (initial angle, pole mass for the +/-20 % perturbation runs,
impulse parameters) is injected through controllerArgs so that a single
controller binary covers every experiment.
"""

import math
from pathlib import Path

ROOT = Path(r"D:\T3_Sim")
WORLDS = ROOT / "worlds"
RUNS = ROOT / "runs"
CONTROLLER = "balance"

CART_MASS = 0.50
POLE_MASS = 0.10
POLE_LEN = 0.50          # total rod length [m]
POLE_COM = 0.25          # pivot -> CoM [m]  == l in the model

TEMPLATE = r"""#VRML_SIM R2025a utf8

WorldInfo {
  title "__TITLE__"
  basicTimeStep 5
  physicsDisableTime 3600
  gravity 9.81
}
Viewpoint {
  orientation 0 0 1 0
  position 0 -2.6 1.35
  fieldOfView 0.85
}
Background {
  skyColor [ 0.16 0.18 0.22 ]
}
Solid {
  translation 0 0 -0.011
  children [
    Shape {
      appearance PBRAppearance { baseColor 0.30 0.32 0.36 roughness 0.95 metalness 0 }
      geometry Box { size 5 1.6 0.02 }
    }
  ]
  boundingObject Box { size 5 1.6 0.02 }
  name "ground"
}
Solid {
  translation 0 0 0.012
  children [
    Shape {
      appearance PBRAppearance { baseColor 0.62 0.64 0.70 roughness 0.35 metalness 0.8 }
      geometry Box { size 2.4 0.05 0.024 }
    }
  ]
  boundingObject Box { size 2.4 0.05 0.024 }
  name "rail"
}
Robot {
  name "cart_pole"
  controller "__CONTROLLER__"
  controllerArgs [ "__ALGO__" "__CSV__" "__FIMP__" "__TIMP__" "__DURIMP__" "__CONST__" ]
  children [
    SliderJoint {
      jointParameters JointParameters {
        axis 1 0 0
        minStop -0.95
        maxStop 0.95
      }
      device [
        LinearMotor {
          name "cart_motor"
          maxForce 20
        }
        PositionSensor {
          name "cart_ps"
        }
      ]
      endPoint Solid {
        translation 0 0 0.06
        children [
          Shape {
            appearance PBRAppearance { baseColor 0.20 0.45 0.75 roughness 0.4 metalness 0.1 }
            geometry Box { size 0.30 0.18 0.10 }
          }
          HingeJoint {
            jointParameters HingeJointParameters {
              axis 0 1 0
              anchor 0 0 0.05
              position __INIT_ANGLE__
            }
            device [
              PositionSensor {
                name "pole_ps"
              }
            ]
            endPoint Solid {
              translation 0 0 __POLE_ORIGIN__
              children [
                Shape {
                  appearance PBRAppearance { baseColor 0.85 0.65 0.20 roughness 0.5 metalness 0.05 }
                  geometry Box { size 0.024 0.024 __POLE_LEN__ }
                }
                Gyro {
                  name "pole_gyro"
                }
              ]
              boundingObject Box { size 0.024 0.024 __POLE_LEN__ }
              physics Physics {
                density -1
                mass __POLE_MASS__
                centerOfMass [ 0 0 0 ]
                inertiaMatrix [ __POLE_I__ __POLE_I__ 1e-06 0 0 0 ]
              }
            }
          }
        ]
        boundingObject Transform {
          translation 0 0 -0.01
          children [
            Box { size 0.30 0.18 0.06 }
          ]
        }
        physics Physics {
          density -1
          mass __CART_MASS__
        }
      }
    }
  ]
}
Robot {
  name "experiment"
  controller "supervisor"
  controllerArgs [ "__TEND__" ]
  supervisor TRUE
}
"""


def make_world(name, algo, csv_path, init_deg=0.0, pole_mass=POLE_MASS,
               f_imp=0.0, t_imp=1.0, dur_imp=0.1, t_end=8.2, const_force=0.0,
               title=None):
    inertia = pole_mass * POLE_LEN ** 2 / 12.0
    text = (TEMPLATE
            .replace("__TITLE__", title or name)
            .replace("__TEND__", f"{t_end:g}")
            .replace("__CONTROLLER__", CONTROLLER)
            .replace("__ALGO__", algo)
            .replace("__CSV__", str(csv_path).replace("\\", "/"))
            .replace("__FIMP__", f"{f_imp:g}")
            .replace("__TIMP__", f"{t_imp:g}")
            .replace("__DURIMP__", f"{dur_imp:g}")
            .replace("__CONST__", f"{const_force:g}")
            .replace("__INIT_ANGLE__", f"{math.radians(init_deg):.6f}")
            .replace("__POLE_MASS__", f"{pole_mass:g}")
            .replace("__POLE_COM__", f"{POLE_COM:g}")
            .replace("__POLE_ORIGIN__", f"{0.05 + POLE_COM:g}")
            .replace("__POLE_LEN__", f"{POLE_LEN:g}")
            .replace("__POLE_I__", f"{inertia:.8f}")
            .replace("__CART_MASS__", f"{CART_MASS:g}"))
    path = WORLDS / f"{name}.wbt"
    path.write_text(text, encoding="utf-8")
    return path


def main():
    WORLDS.mkdir(parents=True, exist_ok=True)
    RUNS.mkdir(parents=True, exist_ok=True)
    made = []
    for algo in ("pd", "lqr"):
        made.append(make_world(f"exp_{algo}_release", algo,
                               RUNS / f"{algo}_release.csv", init_deg=10.0,
                               title=f"{algo.upper()} - 10 deg release"))
        made.append(make_world(f"exp_{algo}_impulse", algo,
                               RUNS / f"{algo}_impulse.csv", init_deg=0.0,
                               f_imp=8.0, t_imp=1.0, dur_imp=0.1,
                               title=f"{algo.upper()} - 0.1 s 8 N impulse"))
        for sign, mass in (("plus20", POLE_MASS * 1.2), ("minus20", POLE_MASS * 0.8)):
            made.append(make_world(f"exp_{algo}_mass_{sign}", algo,
                                   RUNS / f"{algo}_mass_{sign}.csv",
                                   init_deg=10.0, pole_mass=mass,
                                   title=f"{algo.upper()} - pole mass {sign}"))
    # plant identification: free fall and a constant-force step
    made.append(make_world("ident_freefall", "off", RUNS / "ident_freefall.csv",
                           init_deg=10.0, t_end=1.0,
                           title="identification - free fall from 10 deg"))
    made.append(make_world("ident_force", "const", RUNS / "ident_force.csv",
                           init_deg=0.0, t_end=1.0, const_force=5.0,
                           title="identification - 5 N force step"))
    for p in made:
        print(p)


if __name__ == "__main__":
    main()

