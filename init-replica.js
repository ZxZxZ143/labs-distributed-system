// Preserve an existing replica set and its data on repeated execution.
let initialized = false;
try {
    const status = rs.status();
    if (status.set !== "rs0") {
        throw new Error("Unexpected replica set: " + status.set);
    }
    initialized = true;
} catch (error) {
    if (error.code !== 94 && error.codeName !== "NotYetInitialized") {
        throw error;
    }
}

if (initialized) {
    print("Replica set rs0 is already initialized; configuration preserved.");
} else {
    const result = rs.initiate({
        _id: "rs0",
        members: [
            { _id: 0, host: "mongo1:27017" },
            { _id: 1, host: "mongo2:27017" },
            { _id: 2, host: "mongo3:27017" }
        ]
    });
    printjson(result);
    if (result.ok !== 1) {
        throw new Error("Replica set initialization failed");
    }
}
