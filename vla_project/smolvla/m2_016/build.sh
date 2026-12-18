set -eu
g++ -O2 -fPIC -shared -std=c++17 -I/usr/include/bullet "$(dirname "$0")/contact16.cpp" -o cache/contact16.so -lBulletDynamics -lBulletCollision -lLinearMath
