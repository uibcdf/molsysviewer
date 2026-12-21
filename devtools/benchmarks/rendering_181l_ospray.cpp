// Render the frozen 181L comparison input with the OSPRay 3.2 CPU path tracer.
#include <ospray/ospray.h>
#include <ospray/ospray_util.h>

#include <array>
#include <chrono>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <stdexcept>
#include <vector>

template<typename T> void read(std::ifstream &stream, T *values, size_t count) {
    stream.read(reinterpret_cast<char *>(values), static_cast<std::streamsize>(sizeof(T) * count));
    if (!stream) throw std::runtime_error("Incomplete 181L offscreen scene.");
}

template<typename T> void array(OSPObject object, const char *name, OSPDataType kind, const std::vector<T> &values) {
    auto shared = ospNewSharedData1D(values.data(), kind, values.size());
    auto owned = ospNewData(kind, values.size());
    ospCopyData(shared, owned);
    ospCommit(owned);
    ospSetObject(object, name, owned);
    ospRelease(owned);
    ospRelease(shared);
}

int main(int argc, char **argv) {
    if (argc != 4) return 2;
    const char *arguments[] = {argv[0], "--osp:num-threads=2"};
    int nargs = 2;
    if (ospInit(&nargs, arguments) != OSP_NO_ERROR) return 2;
    ospDeviceSetErrorCallback(ospGetCurrentDevice(), [](void *, OSPError, const char *message) {
        std::cerr << message << '\n';
    }, nullptr);
    std::ifstream input(argv[1], std::ios::binary);
    std::array<float, 10> camera_data;
    std::array<uint32_t, 3> dimensions;
    read(input, camera_data.data(), camera_data.size());
    read(input, dimensions.data(), dimensions.size());
    const auto [width, height, meshes] = dimensions;
    if (!width || !height || width > 4096 || height > 4096 || meshes != 2) return 2;
    auto camera = ospNewCamera("perspective");
    const char *vectors[] = {"position", "direction", "up"};
    for (size_t i = 0; i < 3; ++i)
        ospSetVec3f(camera, vectors[i], camera_data[3 * i], camera_data[3 * i + 1], camera_data[3 * i + 2]);
    ospSetFloat(camera, "fovy", camera_data[9]);
    ospSetFloat(camera, "aspect", float(width) / float(height));
    ospCommit(camera);
    std::vector<OSPGeometricModel> models;
    for (uint32_t i = 0; i < meshes; ++i) {
        uint32_t lengths[2];
        float paint[4];
        read(input, lengths, 2);
        read(input, paint, 4);
        if (!lengths[0] || !lengths[1] || lengths[0] > 1000000 || lengths[1] > 2000000) return 2;
        std::vector<std::array<float, 3>> vertices(lengths[0]);
        std::vector<std::array<uint32_t, 3>> faces(lengths[1]);
        read(input, vertices.data(), vertices.size());
        read(input, faces.data(), faces.size());
        auto geometry = ospNewGeometry("mesh");
        array(geometry, "vertex.position", OSP_VEC3F, vertices);
        array(geometry, "index", OSP_VEC3UI, faces);
        ospCommit(geometry);
        auto material = ospNewMaterial("obj");
        ospSetVec3f(material, "kd", paint[0], paint[1], paint[2]);
        ospSetVec3f(material, "ks", 0, 0, 0);
        ospSetFloat(material, "d", paint[3]);
        ospCommit(material);
        auto model = ospNewGeometricModel(geometry);
        ospSetObject(model, "material", material);
        ospCommit(model);
        ospRelease(geometry);
        ospRelease(material);
        models.push_back(model);
    }
    auto group = ospNewGroup();
    array(group, "geometry", OSP_GEOMETRIC_MODEL, models);
    ospCommit(group);
    auto instance = ospNewInstance(group);
    ospCommit(instance);
    auto ambient = ospNewLight("ambient");
    ospSetFloat(ambient, "intensity", 0.35f);
    ospCommit(ambient);
    auto sun = ospNewLight("distant");
    ospSetVec3f(sun, "direction", 0.15f, 0.45f, -1.0f);
    ospSetFloat(sun, "intensity", 0.9f);
    ospSetFloat(sun, "angularDiameter", 0.25f);
    ospCommit(sun);
    auto world = ospNewWorld();
    array(world, "instance", OSP_INSTANCE, std::vector{instance});
    array(world, "light", OSP_LIGHT, std::vector{ambient, sun});
    ospCommit(world);

    auto renderer = ospNewRenderer("pathtracer");
    ospSetVec4f(renderer, "backgroundColor", 0, 0, 0, 0);
    ospSetInt(renderer, "pixelSamples", std::stoi(argv[2]));
    ospSetInt(renderer, "maxPathLength", 8);
    ospCommit(renderer);
    auto framebuffer = ospNewFrameBuffer(width, height, OSP_FB_SRGBA, OSP_FB_COLOR);
    const auto start = std::chrono::steady_clock::now();
    ospRenderFrameBlocking(framebuffer, renderer, camera, world);
    const auto seconds = std::chrono::duration<double>(std::chrono::steady_clock::now() - start).count();
    auto rgba = static_cast<const char *>(ospMapFrameBuffer(framebuffer));
    if (!rgba) return 1;
    std::ofstream output(argv[3], std::ios::binary);
    for (size_t y = height; y > 0; --y) output.write(rgba + 4 * width * (y - 1), 4 * width);
    output.close();
    ospUnmapFrameBuffer(rgba, framebuffer);
    std::cout << seconds << '\n';
    for (auto model : models) ospRelease(model);
    for (auto object : std::array<OSPObject, 8>{framebuffer, renderer, world, sun, ambient, instance, group, camera})
        ospRelease(object);
    ospShutdown();
    return output ? 0 : 1;
}
