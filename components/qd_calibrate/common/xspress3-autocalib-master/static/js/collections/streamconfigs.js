define(['backbone', 'utils/kvcollection'], function(Backbone, KVCollection) {

	return Backbone.Collection.extend(_.extend({}, KVCollection, {
		url: '/scope/configs',

		valueAttribute: 'config',
		keyAttribute: 'config',
	}))



})