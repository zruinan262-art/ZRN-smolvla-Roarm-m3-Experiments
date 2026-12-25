// Append a read-only observer to the unmodified scene, in a temporary build.
#include "contact.cpp"

// One row per finger. Only read positive-distance points with normal impulse.
// Fields: count, minimum separation (m), scalar impulse (N s), net impulse xyz.
extern "C" void positiveImpulse(Table *scene, double *result) {
    for (int i = 0; i < scene->dispatcher.getNumManifolds(); ++i) {
        auto m = scene->dispatcher.getManifoldByIndexInternal(i);
        auto first = m->getBody0(), second = m->getBody1();
        bool onFirst = first->getUserIndex() == 11;
        if (!onFirst && second->getUserIndex() != 11) continue;
        int linkId = (onFirst ? second : first)->getUserIndex();
        if (linkId != 5 && linkId != 6) continue;
        double *row = result + 6 * (linkId - 5);
        for (int j = 0; j < m->getNumContacts(); ++j) {
            const auto &p = m->getContactPoint(j);
            if (p.getDistance() <= 0 || p.getAppliedImpulse() <= 0) continue;
            double gap = p.getDistance();
            if (row[0] == 0 || gap < row[1]) row[1] = gap;
            row[0] += 1;
            row[2] += p.getAppliedImpulse();
            for (int k = 0; k < 3; ++k) {
                double impulse = double(p.m_normalWorldOnB[k]) * p.getAppliedImpulse()
                    + double(p.m_lateralFrictionDir1[k]) * p.m_appliedImpulseLateral1
                    + double(p.m_lateralFrictionDir2[k]) * p.m_appliedImpulseLateral2;
                row[3 + k] += onFirst ? impulse : -impulse;
            }
        }
    }
}
