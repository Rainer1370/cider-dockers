define(['backbone', 'models/streamsetup'], function(Backbone, StreamSetup) {

	return Backbone.Collection.extend({
		model: StreamSetup,
		url: '/server/scope/setup',
	})

})
