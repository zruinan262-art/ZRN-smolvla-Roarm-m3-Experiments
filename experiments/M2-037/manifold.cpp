// Passive readout appended at compile time to the same offline Bullet kernel.
// The caller zeroes the array before each call. No controller uses this output.
#include "contact.cpp"

extern "C" void sampleManifolds(Table *scene, double *summary) {
    const int n = scene->dispatcher.getNumManifolds();
    for (int i = 0; i < n; ++i) {
        auto m = scene->dispatcher.getManifoldByIndexInternal(i);
        auto g = m->getBody0();
        auto b = m->getBody1();
        if (g->getUserIndex() == 11) std::swap(g, b);
        int linkId = g->getUserIndex();
        if (b->getUserIndex() != 11 || (linkId != 5 && linkId != 6)) continue;

        for (int j = 0; j < m->getNumContacts(); ++j) {
            const auto &point = m->getContactPoint(j);
            double distance = point.getDistance();      // m
            double impulse = point.getAppliedImpulse(); // N s
            int group = (linkId - 5) * 2 + (distance > 0.0);
            double *row = summary + 6 * group;
            if (row[0] == 0.0 || distance < row[1]) row[1] = distance;
            row[0] += 1.0;
            row[2] += impulse;
            if (impulse <= 0) continue;
            row[3] = std::max(row[3], distance);
            if (g->getUserIndex2() == 2) {
                row[4] += impulse;
                if (point.m_contactPointFlags & BT_CONTACT_FLAG_CONTACT_STIFFNESS_DAMPING)
                    row[5] += impulse;
            }
        }
    }
}
