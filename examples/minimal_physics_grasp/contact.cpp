// Offline Bullet scene only. Units are metres, kilograms, seconds.
#include <btBulletDynamicsCommon.h>
#include <vector>
#include <memory>
#include <cmath>
using namespace std;
using V = btVector3;
using T = btTransform;

// Detect overlap before accepting a proposed arm transform.
struct Hit : btCollisionWorld::ContactResultCallback {
    float depth = 0;
    btScalar addSingleResult(btManifoldPoint& pt, const btCollisionObjectWrapper*, int, int,
                             const btCollisionObjectWrapper*, int, int) override {
        depth = max(depth, -pt.getDistance());
        return 0;
    }

};
static double mass = .025, mu = .6, hz = 120, it = 30;
extern "C" void config22(double m, double f, double h, double n) {
    mass = m;
    mu = f;
    hz = h;
    it = n;
}

static bool guard;
extern "C" void plane(int on) {
    guard = on;
}

static double stiffness, damping, pad;
static bool basket;

// Override only the inner faces of the two local patches against the ball.
static bool paper(btManifoldPoint& p, const btCollisionObjectWrapper* A, int, int,
                  const btCollisionObjectWrapper* B, int, int) {
    auto a = A->getCollisionObject(), b = B->getCollisionObject();
    bool first = a->getUserIndex() == 11;
    auto grip = first ? b : a;
    if (!first && b->getUserIndex() != 11) return false;
    int id = grip->getUserIndex();
    if (id != 5 && id != 6) return false;
    auto m = grip->getWorldTransform();
    V x = m.invXform(first ? p.getPositionWorldOnB() : p.getPositionWorldOnA());
    V n = m.getBasis().transpose() * (p.m_normalWorldOnB * (first ? 1 : -1));
    bool inner = id ==
                 5 ? (x.z() > .079 && x.x() > -.012 && n.x() > .8) : (x.x() > .022 && x.y() < -.004 &&
                                                                      n.y() < -.8);
    if (!inner || grip->getUserIndex2() != 2) return false;
    if (pad >= 0) p.m_combinedFriction = pad;
    if (stiffness > 0) {
        p.m_contactPointFlags |= BT_CONTACT_FLAG_CONTACT_STIFFNESS_DAMPING;
        p.m_combinedContactStiffness1 = stiffness;
        p.m_combinedContactDamping1 = damping;
    }
    return true;
}

extern "C" void extra(double k, double d, double f, int box) {
    stiffness = k;
    damping = d;
    pad = f;
    basket = box;
    gContactAddedCallback = paper;
}


// Collision IDs 0–6 are links, 8 is the table, 9 is the tray and 11 is the free sphere.
struct Table {
    vector<vector<V> > points;
    btDefaultCollisionConfiguration config;
    btCollisionDispatcher dispatcher{&config};
    btDbvtBroadphase bp;
    btSequentialImpulseConstraintSolver solver;
    btDiscreteDynamicsWorld w{&dispatcher, &bp, &solver, &config};
    vector<unique_ptr<btCollisionShape> > shapes;
    vector<unique_ptr<btDefaultMotionState> > states;
    vector<unique_ptr<btRigidBody> > bodies;
    vector<int> links;
    vector<btRigidBody*> arm;
    btRigidBody *ball[3];
    Table() {
        w.setGravity(V(0, 0, -9.81));
        w.getSolverInfo().m_numIterations = it;
        w.getSolverInfo().m_solverMode |= SOLVER_USE_2_FRICTION_DIRECTIONS |
                                          SOLVER_DISABLE_VELOCITY_DEPENDENT_FRICTION_DIRECTION;
    }

    ~Table() {
        for (auto& b:bodies) w.removeRigidBody(b.get());
    }

    btRigidBody* add(btCollisionShape* s, V pos, float mass, int id, bool kine = false) {
        shapes.emplace_back(s);
        states.emplace_back(new btDefaultMotionState(T(btQuaternion::getIdentity(), pos)));
        V inertia(0, 0, 0);
        if (mass) s->calculateLocalInertia(mass, inertia);
        bodies.emplace_back(new btRigidBody(mass, states.back().get(), s, inertia));
        auto b = bodies.back().get();
        b->setUserIndex(id);
        b->setFriction(kine ? .85 : .6);
        if (kine) {
            b->setCollisionFlags(b->getCollisionFlags() | btCollisionObject::CF_KINEMATIC_OBJECT);
            arm.push_back(b);
            links.push_back(id);
        }
        b->setActivationState(DISABLE_DEACTIVATION);
        w.addRigidBody(b);
        return b;
    }

    void box(V p, V dim, int id) {
        add(new btBoxShape(dim * .5), p, 0, id);
    }

};
static T link(const double* a) {
    return T(btMatrix3x3(a[0], a[1], a[2], a[4], a[5], a[6], a[8], a[9], a[10]), V(a[3], a[7], a[11]));
}

extern "C" Table* create(const double *s, const double *b) {
    auto t = new Table;
    t->box(V(.2375, -.020, -.014), V(.565, .800, .028), 8);
    if (basket) for (int i = 0; i < 1; i++) {
            auto o = V(b[i * 3], b[i * 3 + 1], 0);
            t->box(o + V(0, 0, .002), V(.115, .136, .004), 9 + i);
            for (int sign:{1, -1}) {
                t->box(o + V(.057 * sign, 0, .025), V(.005, .136, .05), 9 + i);
                t->box(o + V(0, .066 * sign, .025), V(.116, .005, .05), 9 + i);
            }
        }
    for (int i = 0; i < 1; i++) {
        auto a = t->ball[i] = t->add(new btSphereShape(0.0225), V(s[3 * i], s[3 * i + 1],
                                                                  s[3 * i + 2]), mass, 11 + i);
        a->setFriction(mu);
        a->setRollingFriction(.003);
        a->setSpinningFriction(.002);
        a->setRestitution(.08);
        a->setCcdMotionThreshold(.005);
        a->setCcdSweptSphereRadius(.020);
    }
    return t;
}

extern "C" void destroy(Table*t) {
    delete t;
}


// Negative vertex count -8 denotes a thin box patch in its parent link frame.
extern "C" void hull(Table*t, int id, const double *x, int n, const double *init) {
    bool sheet = n == -8;
    if (sheet) n = 8;
    auto s = new btConvexHullShape;
    t->points.emplace_back();
    for (int j = 0; j < n; j++) t->points.back().emplace_back(x[3 * j], x[3 * j + 1], x[3 * j + 2]);
    for (int j = 0; j < n; j++) s->addPoint(V(x[3 * j], x[3 * j + 1], x[3 * j + 2]), false);
    s->setMargin(.0001);
    s->recalcLocalAabb();
    s->optimizeConvexHull();
    btCollisionShape* shape = s;
    if (sheet) {
        auto lo = t->points.back()[0], hi = lo;
        for (auto p:t->points.back()) {
            lo.setMin(p);
            hi.setMax(p);
        }
        auto skin = new btBoxShape((hi - lo) * .5);
        auto piece = new btCompoundShape();
        piece->addChildShape(T(btQuaternion::getIdentity(), (hi + lo) * .5), skin);
        t->shapes.emplace_back(s);
        t->shapes.emplace_back(skin);
        shape = piece;
    }
    auto b = t->add(shape, V(0, 0, 0), 0, id, true);
    b->setUserIndex2(id == 5 && t->points.back()[0].z() < .072);
    if (sheet) b->setUserIndex2(2);
    auto m = link(init + 16 * id);
    if (id >= 5) b->setCollisionFlags(
            b->getCollisionFlags() | btCollisionObject::CF_CUSTOM_MATERIAL_CALLBACK);
    b->getMotionState()->setWorldTransform(m);
    b->setWorldTransform(m);
    b->setInterpolationWorldTransform(m);
}


// Integrate one guarded step. Return bits 1 table, 2 rim and 4 self-collision.
// On rejection restore the previous pose. Output offsets are relative to trace column 6.
extern "C" int tick(Table*t, const double*m, double*o, const double*alt) {
    vector<T> prev;
    int reject = 0;
    for (auto a:t->arm) {
        prev.push_back(a->getWorldTransform());
        a->setWorldTransform(link(m + 16 * a->getUserIndex()));
    }
    auto collision = [&](btRigidBody* a, btRigidBody* b) {
                         V la, ua, lb, ub;
                         a->getAabb(la, ua);
                         b->getAabb(lb, ub);
                         if (!TestAabbAgainstAabb2(la, ua, lb, ub)) return 0.f;
                         Hit hit;
                         t->w.contactPairTest(a, b, hit);
                         return hit.depth;
                     };
    o[24] = 0;
    o[25] = 0;
    o[26] = 0;
    if (guard) for (int i = 0; i < t->arm.size(); i++) {
            auto a = t->arm[i];
            int id = a->getUserIndex();
            if (id < 2) continue;
            auto m = a->getWorldTransform();
            for (auto p:t->points[i]) {
                V u = m * p;
                if (u.x() >= -.045 && u.x() <= .52 && u.y() >= -.42 && u.y() <= .38 && u.z() < o[42]) {
                    o[42] = u.z();
                    o[43] = id;
                }
                if (u.z() < .0001 && u.x() >= -.045 && u.x() <= .52 && u.y() >= -.42 && u.y() <= .38) {
                    reject |= 1;
                    o[27] = id;
                    o[28] = max(o[28], .0001 - u.z());
                }
            }
        }
    for (auto a:t->arm) {
        int id = a->getUserIndex();
        if (id < 2) continue;
        for (auto& b:t->bodies) {
            int k = b->getUserIndex();
            if (k >= 11 || (k < 8 && k >= id - 1)) continue;
            float depth = collision(a, b.get());
            if (depth <= .00015f) continue;
            if (k < 8) {
                auto ma = a->getWorldTransform(), mb = b->getWorldTransform();
                a->setWorldTransform(a->getInterpolationWorldTransform());
                b->setWorldTransform(b->getInterpolationWorldTransform());
                float prior = collision(a, b.get());
                a->setWorldTransform(ma);
                b->setWorldTransform(mb);
                o[24] = max(o[24], double(prior));
                o[25] = max(o[25], double(depth));
                if (prior > 0 && depth <= prior + 1e-6f) continue;
            }
            if (k == 8) {
                o[44] = max(o[44], double(depth));
                o[27] = id;
                o[28] = max(o[28], double(depth));
            }
            reject |= k == 8 ? 1 : k >= 9 ? 2 : 4;
        }
    }
    if (reject && alt) {
        for (int i = 0; i < (int)t->arm.size(); i++) t->arm[i]->setWorldTransform(prev[i]);
        int second = tick(t, alt, o, nullptr);
        o[29] = second ? 0 : 1;
        return reject | second;
    }
    for (int i = 0; i < (int)t->arm.size(); i++) {
        auto a = t->arm[i];
        T next = reject ? prev[i] : a->getWorldTransform();
        a->setWorldTransform(prev[i]);
        a->getMotionState()->setWorldTransform(next);
    }
    t->w.stepSimulation(float(1 / hz), 1, float(1 / hz));
    for (int i = 0; i < 1; i++) {
        auto a = t->ball[i];
        auto v = a->getWorldTransform().getOrigin();
        for (int j = 0; j < 3; j++) {
            o[8 * i + j] = v[j];
            o[8 * i + 3 + j] = a->getLinearVelocity()[j];
        }
        o[8 * i + 6] = o[8 * i + 7] = 0;
    }
    for (int i = 0; i < t->dispatcher.getNumManifolds(); i++) {
        auto man = t->dispatcher.getManifoldByIndexInternal(i);
        int a = man->getBody0()->getUserIndex(), b = man->getBody1()->getUserIndex();
        if (a < b) swap(a, b);
        if (a < 11) continue;
        if (b >= 7) {
            for (int j = 0; j < man->getNumContacts();
                 j++) if (man->getContactPoint(j).getDistance() <= 0) {
                    o[45] = int(o[45]) | (1 << b);
                    o[56] = man->getContactPoint(j).m_combinedFriction;
                };
            for (int j = 0; j < man->getNumContacts();
                 j++) o[26] = max(o[26], -double(man->getContactPoint(j).getDistance()));
            continue;
        }
        double *x = o + 8 * (a - 11);
        for (int j = 0; j < man->getNumContacts(); j++) {
            auto &p = man->getContactPoint(j);
            if (p.getDistance() <= 0) {
                if (b == 5 || b == 6) {
                    if (b == 5 &&
                        (man->getBody0()->getUserIndex() ==
                         5 ? man->getBody0() : man->getBody1())->getUserIndex2() == 1) o[53] = 1;
                    int z = 30 + 4 * (a - 11) + 2 * (b - 5);
                    o[54 + b - 5] = p.m_combinedFriction;
                    o[z] += p.getAppliedImpulse() * hz;
                    V n = p.m_normalWorldOnB * (man->getBody0()->getUserIndex() == 11 ? 1 : -1);
                    V force = n * p.getAppliedImpulse() * hz;
                    V tangent =
                        (p.m_lateralFrictionDir1 * p.m_appliedImpulseLateral1 + p.m_lateralFrictionDir2 *
                         p.m_appliedImpulseLateral2) * hz *
                        (man->getBody0()->getUserIndex() == 11 ? 1 : -1);
                    V point =
                        (man->getBody0()->getUserIndex() ==
                         11 ? p.getPositionWorldOnB() : p.getPositionWorldOnA());
                    for (int l = 1; l <= b; l++) {
                        auto a = link(m + 16 * l);
                        o[56 + l] += (point - a.getOrigin()).cross(-force - tangent).dot(
                            a.getBasis().getColumn(2));
                    }
                    for (int l = 0; l < 3; l++) o[63 + l] += force[l] + tangent[l];
                    for (int k = 0; k < 3; k++) o[46 + 3 * (b - 5) + k] += force[k];
                    if (b == 6) {
                        auto g = link(m + 96);
                        o[52] += (p.getPositionWorldOnB() - g.getOrigin()).cross(-force).dot(
                            g.getBasis().getColumn(2));
                    }
                    o[z + 1] += hypot(p.m_appliedImpulseLateral1, p.m_appliedImpulseLateral2) * hz;
                }
                x[6] = (int(x[6]) | (1 << b));
                x[7] = max(x[7], -double(p.getDistance()));
            }
        }
    }
    return reject;
}
