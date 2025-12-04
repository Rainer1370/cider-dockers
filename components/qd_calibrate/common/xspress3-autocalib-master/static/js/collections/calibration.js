define(['backbone', 'models/calibration', 'utils/kvcollection'], function(Backbone, Calibration, KVCollection) {

	return Backbone.Collection.extend(_.extend({}, KVCollection, {
		model: Calibration,
		url: '/server/calibration',

		valueAttribute: 'key',
		keyAttribute: 'key',
	}))

})