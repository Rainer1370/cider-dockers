define(['backbone', 'models/setting', 'utils/kvcollection'], function(Backbone, Setting, KVCollection) {

	return Backbone.Collection.extend(_.extend({}, KVCollection, {
		model: Setting,
		url: '/server/setting',

		valueAttribute: 'name',
		keyAttribute: 'name',
	}))

})